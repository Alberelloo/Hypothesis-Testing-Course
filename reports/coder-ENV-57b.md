# Отчёт кодера — ENV-57b: кодовые ячейки в чтении свёрнуты по умолчанию

Задача: второй шаг ENV-57 (спека `specs/ENV-57.md` §2.3, инварианты ENV-176, ENV-176.1). База `0dcebb1`
(на момент коммита), ветка `autonomous-merged`.

## 1. Что изменено

| Файл | Правка |
|---|---|
| `env/js/render.js` | Один механизм свёртки кода — нативный `<details class="code-block">` со сводкой `<summary class="code-toggle">` (`codeDetails(title, key, folded, opts)`): `open = reveal[key] ?? !folded`, `toggle` после действия пользователя → `opts.onToggle(key, det.open)`. Одиночная ячейка (`show` и `collapse` — прежние две ветки `renderCode` удалены): `<details class="code-block"><summary class="code-toggle">Код · N строк</summary><pre class="code">…</pre></details>` + `[interactive-mark]` + `div.outputs[data-cell-out]` за ним. Группа (`renderGroupBlock`): обёртка `div.code-group[data-group][id]` → один `<details class="code-block">` (сводка `Функции · 3 ячейки · 48 строк`, состояние — reveal по первой ячейке) со всеми `pre.code`, затем по порядку пометки и выводы каждой ячейки — вне `<details>`. Правило свёртки `codeFoldedDefault(cell, lines, opts, template)`: заготовка → не свёрнута; явный `collapse` → свёрнут; в чтении (`opts.foldCode`) → свёрнут весь код; иначе (ведущий/аудитория) — прежнее `lines > LONG_CODE_LINES` (15). `codeLines`, `codeTitle`, `isTemplate` (`TEMPLATE_MARK = 'ВАШ КОД'`), `groupTitle` с согласованием чисел. `renderCellList` передаёт `foldCode: opts.foldCode`; `renderPracticeList` для `.self-block` («Решите сами») передаёт `foldCode: false`. Кнопки «Показать код»/«Скрыть код», класс `code-collapsed`, `aria-expanded` у кнопки удалены. `solutionDetails`, `renderSolutionBlock`, `appendSolutionCell`, `renderPracticeSolution`, ветка `hide` — без изменений. |
| `env/js/read.js` | `renderOpts()`: `foldCode: true` (+ комментарий). Импорты, загрузки, ENV-26 — без изменений. |
| `env/css/app.css` | Удалены `.code-block { position: relative }`, кнопочные `.code-block .code-toggle`, `.code-group .code-toggle`, `.code-collapsed .code { display: none }` (оба). Добавлены `summary.code-toggle { font-size: 0.82em; color: var(--muted); cursor: pointer }`, `:hover { color: var(--text) }`, `:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px }`, `details.code-block > .code { margin: 0.4em 0 0 }`, `details.code-block > summary + .code { margin-top: 0 }`, `.code-group .outputs { margin: 0.4em 0 }`. Рамку, фон, отступы и кегль сводки блоку даёт общее правило `details` / `details summary` (600, `--accent`) — не менялось. |
| `tests/test_ENV51.py` | `MEASURE`: `details` считает `details:not(.code-block)` (решения и явные details из markdown — то, что было до свёртки кода), отдельно добавлен `codeDetails = details.code-block`; в проверке l08 добавлен `assert top08["codeDetails"] >= 10` (раньше «в l08 нет ни details, ни group» — теперь там 20 кодовых details). Смысл теста ENV-51 (воздух, полоса прогресса, порядок ячеек) не менялся. |
| `tests/test_ENV57b.py` | Новый файл, 8 тестов (§4). |

Ноутбуки, `site/build_site.py`, `practice-kit/**`, `ai-track/**`, `tests/test_ENV01.py`, часы — не тронуты.

## 2. Структура DOM: было → стало

```
чтение (read.html), ячейка show/collapse
было:  <div class="cell cell-code" data-cell="i" id="cell-i">
         <button class="code-toggle" aria-expanded="true">Скрыть код</button>   ← только для длинного кода
         <pre class="code">…</pre>                                              (для длинного — display: none)
         <div class="outputs" data-cell-out="i">…</div>
стало: <div class="cell cell-code" data-cell="i" id="cell-i">
         <details class="code-block">                                           ← закрыт (в чтении — всегда, кроме заготовок)
           <summary class="code-toggle">Код · N строк</summary>
           <pre class="code">…</pre>                                            (в DOM, display: block, скрыт закрытым details)
         </details>
         <div class="outputs" data-cell-out="i">…</div>                         ← видна всегда

группа
было:  <div class="code-group" data-group="g" id="cell-i"><button class="code-toggle">Функции · 3 ячеек · 48 строк</button>
         <pre class="code">…</pre>×k  (display: none)  + пометки и выводы каждой ячейки
стало: <div class="code-group" data-group="g" id="cell-i">
         <details class="code-block"><summary class="code-toggle">Функции · 3 ячейки · 48 строк</summary><pre class="code">…</pre>×k</details>
         [interactive-mark] <div class="outputs" data-cell-out="i1">…</div>  … ×k      ← видны всегда
```

Отступление от эскиза спеки: обёртка `div.code-group[data-group][id]` оставлена прямым потомком `#app`, а
`details.code-block` стоит внутри неё — иначе ломаются измерения ENV-51 (`steps` по `.code-group`) и привязка
`#cell-N`/`data-cell` (ENV-26, ENV-40, ENV-48). Селекторы спеки сохранены: `details:not([open])` +
`summary.code-toggle` для свёрнутого кода, `[data-cell-out]` вне `details`, `.self-block` и решения — без свёртки.

Что видно / скрыто (стенд, `read.html`, 24 занятия; числа — по данным бандла и детектору `window.__env176()`):

| | блоков `details.code-block` | закрыто | открыто |
|---|---|---|---|
| чтение | 487 = 432 одиночных + 55 групп (122 ячейки) | **432** (весь код, в т.ч. короткий ≤ 3 строк — 45 ячеек, и 5 `collapse`) | 55 — только заготовки «ВАШ КОД»: 54 одиночных (p1 4, p2 6, p3 13, p4 13, p5 6, p6 7, p7 5) + 1 группа (p7 g4) |
| ведущий / аудитория (дефолт прежний) | те же блоки | длинный (> 15 строк: 240 одиночных вместе с `collapse`, 54 группы) и все 5 `collapse` | короткий: 192 одиночные ячейки и 1 группа |

Всегда видно и вне `<details>`: выводы всех 618 show-ячеек и ячеек групп (`[data-cell-out]`, в l06 22/22 видимы),
пометки интерактива, код решений в открытом `details.solution` (вложенных `details.code-block` в решении — 0),
заготовки `.self-block` (p5: стартовые ячейки открыты; длинные проверочные — 21/31 строка — свёрнуты по прежнему
правилу `> 15`). Скрыто только содержимое закрытых `details.code-block`; `display: none` у кода нет ни в CSS, ни
в DOM (`getComputedStyle(pre).display === 'block'`, код в DOM — `checkVisibility()` = false). Раньше в чтении
открытыми были 192 одиночные ячейки ≤ 15 строк и 1 группа (закрыты 240 длинных/`collapse` и 54 группы) — теперь
закрыты все 432 блока без заготовок.

## 3. Решения (для ревьюера)

1. **Заготовки «ВАШ КОД» не сворачиваются целиком** (вопрос 6 спеки открыт; требование формана: «заготовки не
   должны исчезнуть за свёртку»). Правило в одном месте — `codeFoldedDefault(..., template)`: ячейка с пометкой
   или группа, где она есть хотя бы в одной ячейке, не свёрнуты ни в одном режиме. Для практик без разметки
   ENV-08b (p1–p4, p6, p7) других признаков заготовки в данных нет (`prole`/`phase` есть только у p5) —
   поэтому маркер текстовый. Если ревьюер сочтёт, что в чтении заготовки тоже надо свернуть, правка — одна
   строка (`if (template) return false;` → убрать), тесты §4 переверсятся вместе (в `source_problems` — мутация).
2. **Заготовка — тот же `<details>`, но открытый.** Альтернатива «голый `pre`» означала бы вторую ветку рендера
   кода и два вида блока в практике; сводка «Код · N строк» над открытой заготовкой — единственное видимое
   отличие. То же для `.self-block`: `foldCode: false` включает прежнее правило, а не «всегда открыто».
3. **`.self-block` — через `foldCode: false`**, а не через `template`: в p5 стартовые ячейки содержат «ВАШ КОД»
   (открыты и так), проверочные (check, 21/31 строка) — нет, и они остаются свёрнутыми как раньше.
4. **Сводка.** Код ≤ 3 строк без вывода получает ту же сводку «Код · N строк(а/и)» (спека: «→ summary»), число —
   по показанному исходнику (`currentSource`, с правками ведущего). Сводка группы согласована: «3 ячейки · 48 строк»
   (было «3 ячеек»; шаблон формата ENV-06 A.6 менялся только согласованием — `test_ENV06` зелёный).
5. **Запись reveal — по действию пользователя, а не по значению `open`.** У раскрытого по умолчанию `<details>`
   Chrome шлёт первичный `toggle` — его писать нельзя (дефолт засорял бы `lectorium.reveal.v1`: p5 писал
   `{"5":true,…}` просто при открытии страницы). Первая версия защиты («пропустить, пока `open` равен
   начальному») теряла быстрые двойные переключения: Chrome сливает два `toggle` в одно событие с конечным
   состоянием, равным начальному (Enter+Space подряд) — состояние не записывалось; найдено тестом
   `test_env176_1_keyboard_and_no_display_none` (красный на прежней защите). Теперь маркер — `click` по сводке
   (клавиатурные Enter/Space дают тот же синтетический `click`), `toggle` без маркера игнорируется, слитое
   событие пишет конечное состояние.
6. **Клавиатура нативная** (ENV-176.1): `summary` в порядке Tab (`tabIndex` 0, `display: list-item`), Enter
   переключает на keydown, Space — на keyup; в ведущем `onKey` уже считал `summary` элементом управления
   (Space не листает слайды) — не менялось. Контур фокуса — `:focus-visible` 2px `--accent` (общее правило
   `details summary` ставит `outline: none`).
7. **CSS.** Кнопочные стили удалены, сводка наследует рамку/фон/отступы общего `details`; `details.code-block >
   summary + .code { margin-top: 0 }` убирает двойной воздух между сводкой и кодом; `.code-group` сохранила
   `position: relative; margin: 0.6em 0`.
8. **`tests/test_ENV51.py`** правился по смыслу: `details` там считал решения и явные details, теперь кодовые
   считаются отдельно (`codeDetails`), а l08 (нет ни решений, ни групп) проверяет уже кодовые details.

## 4. Тесты (`tests/test_ENV57b.py`)

| Тест | Что проверяет |
|---|---|
| `test_env176_sources_structure` | ENV-176/176.1 статически: `renderOpts()` чтения передаёт `foldCode: true`; `presenter.js`/`audience.js` не задают `foldCode`; `renderCellList` пробрасывает `foldCode`, `.self-block` — `foldCode: false`; `codeDetails` строит `details.code-block` + первая `summary.code-toggle`, `open = reveal[key] ?? !folded`, `toggle` после `click` → `onToggle`, правило свёртки (заготовка видна, вне чтения — `LONG_CODE_LINES`); `renderCode`/группа идут через `codeDetails`, вывод группы за `<details>`; нет кнопок/`code-collapsed`; CSS: нет `display: none` у `.code*`, у `.code-toggle` нет `border/padding/background`, есть `summary.code-toggle` 0.82em/`--muted`, hover `--text`, `:focus-visible` 2px `--accent` |
| `test_env176_detectors_are_red_sources` | ENV-176/176.1, 19 подсадок в источники (foldCode убран у чтения / появился у ведущего, self-block без `foldCode: false`, класс details/сводки, `open` без reveal, `onToggle` не вызывается, маркер click убран, защита первичного toggle убрана, заготовка сворачивается, код вне details, вывод внутри details группы, шаблон группы не опознаётся, кнопка вместо сводки, кнопочные стили, фокус убран, `display: none`) — каждая найдена ровно по коду инварианта |
| `test_env176_reading_code_folded[light\|dark]` | ENV-176, headless Chrome: 24 занятия × тема — детектор страницы `window.__env176()` пуст (код без решения/заготовки — в закрытом `details.code-block` с первой `summary.code-toggle`, не видим (`checkVisibility`), не пуст; заготовка открыта и видна; `[data-cell-out]` вне `details.code-block` и виден; нет `button.code-toggle`/`.code-collapsed`); число `details.code-block` == ожиданию по данным (432 + 55), подписи одиночных и групп совпадают с числом строк в данных, заготовок столько же, сколько в данных; предусловие предмета: > 400 блоков, есть группы, > 20 заготовок, есть код ≤ 3 строк. Решение p7 после клика: `pre.code` виден, вложенных code-details 0; `.self-block` p5: код с «ВАШ КОД» виден без клика |
| `test_env176_detectors_are_red_in_page` | подсадки в страницу l06: всё раскрыто (`OPEN_BY_DEFAULT`, `CODE_VISIBLE` ≥ 20), сводка удалена (`NO_SUMMARY`), вывод перенесён в details (`OUTPUT_INSIDE_CODE_DETAILS`), `display: none` на `pre.code` (`DISPLAY_NONE`), старая кнопка (`OLD_TOGGLE`) — множество кодов ровно ожидаемое |
| `test_env176_toggle_persists` | l06: после загрузки `lectorium.reveal.v1` пуст (дефолт не пишется); клик по сводке → `{"l06":{"2":true}}`; после перезагрузки блок раскрыт и код видим; повторный клик → `false`, после перезагрузки закрыт |
| `test_env176_presenter_default_kept` | `presenter.html#l10` без ядра, ArrowRight через все 24 слайда: каждый `details.code-block` раскрыт ⇔ строк ≤ 15 и ячейка не `collapse`; обе ячейки `collapse` (26 и 174 строка) закрыты; сводки того же формата, кнопок нет |
| `test_env176_1_keyboard_and_no_display_none` | ENV-176.1: сводка в порядке Tab, `tabIndex` 0, `display: list-item`, кегль 0.82em (13.8 px); настоящие клавиши CDP: Enter+Space подряд (слитый toggle) → закрыт и записан `false`; Enter → раскрыт, записан `true`; Space → закрыт, записан `false`; фокус остался на сводке, контур `solid 2px`; детектор страницы пуст |

Прогоны:

- `pytest tests/test_ENV57b.py -q` (локально `.venv-tests`, Chrome есть) → **8 passed** (47 с).
- Обязательный набор локально: `pytest tests/test_ENV57b.py tests/test_ENV51.py tests/test_ENV40.py tests/test_ENV26.py tests/test_ENV01.py -q -m "not slow"` → **58 passed** (170 с).
- Соседние модули: `tests/test_ENV08b.py tests/test_ENV48.py tests/test_ENV57c.py tests/test_ENV45.py tests/test_ENV13.py -m "not slow"` → **33 passed, 1 deselected** (66 с); медленный `tests/test_ENV48.py::test_env48_headless_reading_section31_one_chart` → **1 passed** (11 с).
- Остальные ENV-модули рендера/бандла (`tests/test_ENV06.py tests/test_ENV07.py tests/test_ENV08.py tests/test_ENV09.py tests/test_ENV10.py tests/test_ENV11.py tests/test_ENV14.py tests/test_ENV15.py tests/test_ENV17.py tests/test_ENV18.py tests/test_ENV20.py tests/test_ENV21.py tests/test_ENV23.py tests/test_ENV56.py -m "not slow"`) → **266 passed, 1 failed, 8 deselected** (38 с). Единственное падение — `tests/test_ENV18.py::test_env_83_runner_default_args_apply_profile` (`figures/runner.py --lesson 10`: «ячейка l10-recursion-steps: выводов-изображений 3, захвачено фигур 0») — **воспроизводится на чистом HEAD `0dcebb1` во временном worktree**, к ENV-57b отношения не имеет (фигуры/раннер, файлов `figures/` и ноутбуков не касался). `tests/test_ENV02*.py` локально не собираются (нет модуля `websocket` в `.venv-tests`); в Docker `tests/test_ENV02.py tests/test_ENV02c.py tests/test_ENV18.py -q -m "not slow"` → 32 passed, 2 failed: тот же ENV-18 и `test_ENV02.py::test_ENV49_exec_blocked_exactly_pip_cells` — **оба падают и на чистом HEAD `0dcebb1` (временный worktree в том же образе)**, к ENV-57b не относятся.
- Docker `course-tests:latest` (браузера нет → headless-тесты ENV-57b/51/26 skipped): `pytest tests/test_ENV57b.py tests/test_ENV51.py tests/test_ENV40.py tests/test_ENV26.py tests/test_ENV01.py -q -m "not slow"` → **42 passed, 16 skipped** (83 с).
- `python site/build_site.py` → **rc 0** (`lessons: 24`, `env: lessons 24, slides 494`, 8 с); бандл `site_build/env/js/*`, `css/app.css` байт в байт равен исходникам (проверяется и в тесте).

## 5. Скриншоты (стенд)

Стенд пересобран: `powershell -ExecutionPolicy Bypass -File reports-local/stand.ps1` → сборка, контейнер ядра
перезапущен (`kernel ok`), статика `http://127.0.0.1:8000/`. Снято в headless Chrome 1400×900 из стенда
(`reports-local/env57b_shots.py`, состояние reveal очищено перед каждым показом), 16 файлов в
`reports-local/env57b-shots/` (папка игнорируется git):

| Файлы | Что в кадре |
|---|---|
| `env57b-{l06,l10,p5}-{light,dark}-top.png` | верх занятия |
| `env57b-{l06,l10,p5}-{light,dark}-code.png` | первый `details.code-block` по центру кадра (l06 «Код · 23 строки», l10 «Код · 10 строк», p5 «Код · 2 ячейки · 36 строк»): сводка видна, кода нет; выводы ниже — видны |
| `env57b-l06-{light,dark}-open.png` | он же после клика: код раскрыт |
| `env57b-p5-{light,dark}-self.png` | `.self-block` «Решите сами»: заготовка с «ВАШ КОД» видна без клика |

Факты DOM за кадрами (проба `reports-local/_env57b_probe.py` на стенде): l06 — 21 details, все закрыты, сводка
в центре (x 296, y 428, 1048×44), код в DOM (722 символа, `display: block`, не видим), 22/22 выводов видимы;
l10 — 18 закрыт, 32/32 вывода; p5 — 8 details (6 открыты — заготовки/короткие, 2 закрыты), 9/9 выводов,
`pre.code` в `.self-block` видим; тема `data-theme` = light/dark соответствует параметру.

## 6. Что не закрыто

1. **Белый список ENV-01 E** (`tests/test_ENV01.py::ALLOWED_RX`, вне разрешённых путей): после коммита
   `test_ENV01E_diff_within_whitelist` покраснеет на двух новых файлах. Нужны строки (рядом с
   `^tests/test_ENV57c\.py$`, строки 788–791):

   ```python
       r"^tests/test_ENV57b\.py$",
       r"^reports/coder-ENV-57b\.md$",
   ```

   Сейчас ENV-01 зелёный, потому что E смотрит `git diff base..HEAD` — незакоммиченных файлов не видит.
2. **Вопрос 6 спеки** (сворачивать ли заготовки в чтении) решён по требованию формана — не сворачивать;
   решение зафиксировано здесь и в комментарии `codeFoldedDefault`; ADR не писал — решение в границах спеки.
3. В сводке группы согласованы числа («3 ячейки» вместо «3 ячеек»); если где-то в текстах курса цитировалась
   старая подпись, это вне corps'а — grep по репозиторию находил её только в `render.js` (ENV-06 A.6).

## 7. Коммит

`ENV-57b: кодовые ячейки в чтении свёрнуты по умолчанию` — `env/js/render.js`, `env/css/app.css`,
`env/js/read.js`, `tests/test_ENV57b.py`, `tests/test_ENV51.py`, `reports/coder-ENV-57b.md`. Хеш — в ответе
форману.
