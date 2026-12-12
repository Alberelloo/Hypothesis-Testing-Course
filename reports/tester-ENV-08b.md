# TESTER: гейт ENV-08b — инварианты ENV-113…117 и переименование тестов

**Дата:** 2026-12-12. **Роль:** TESTER (код курса не правится; правки — только `tests/test_ENV08b.py`, `env/README.md`, этот отчёт).
**Предмет:** пункты Д2–Д4 `reports/reviewer-ENV-08b.md`; D.1 `specs/ENV-08.md`; блок «ENV-08 · Решения по ревизии 2 спеки»
(`IMPROVEMENT-BACKLOG.md` L1315, ENV-113…117). **Ветка** `autonomous-merged`, HEAD на начало и конец работы `fb55679`
(рабочие правки не закоммичены — коммит за форманом).

## Итог

**PASS по всем пяти инвариантам** ENV-113…117 — независимой проверкой на собранном бандле `site_build/env` (headless Chrome, мои
скрипты и свои ожидания из ноутбука П5 и манифеста): **50 проверок, 0 провалов, 8.0 с**. Тесты переименованы под ID инвариантов,
проверки не тронуты (**6 тестов / 88 assert'ов до и после**). `pytest` в Docker по набору формана — **49 passed, 4 skipped,
2 deselected, rc 0**; на хосте с Chrome `tests/test_ENV08b.py` — **6 passed**; `python site/build_site.py` — **rc 0**.

Д2 и Д3 закрыты. Д4 (регистр имени теста в `env/README.md`) закрыт. **Открыто и требует формана/архитектора:** Д1 в части
номера дополнительных проверок (ревизия 3 спеки ещё не содержит ENV-124…126 — см. §3) и вторая половина Д3 —
регистрация имён в `tests/README.md` (файл вне моих границ, §3.3).

## 1. Инвариант → проверка → результат

Проверки — своим скриптом `reports-local/tester-env08b/independent_check.py` (вне git): собственный статический сервер
`site_build/env`, свой минимальный клиент DevTools (stdlib), своя съёмка DOM; ожидания считаны из `practice.ipynb` П5
(`metadata.practice`: фазы-открыватели `kind`, роли ячеек, тег `solution`) и `manifest.json`, а не из `tests/test_ENV08b.py`.
Логи — `check-log.json`, снимки — `snapshot-before.json`, `snapshot-after.json`, `media-before.json`, `media-after.json` рядом.

| Инвариант | Как проверено (независимо) | Тест с ID | Итог |
|---|---|---|---|
| **ENV-113** блок самостоятельной работы = фаза-точка (`kind: checkpoint`), не роль `task` | Данные: по всем 24 ноутбукам `lesson.practice` манифеста ⇔ `metadata.practice` (расхождений 0, размечена ровно П5); фазы/роли 47 ячеек `data/p5.json` равны разметке ноутбука; точки плана = `K1,K2,K3`; скрытые ячейки только в фазах-точек. DOM: 11 блоков работы (18 ячеек, `[[4,5],[9,10],[14,15],[19,20],[23],[26,27],[29,30],[34,35],[39],[42],[44]]`) = подряд идущие не-решения фаз-точек; вне точек блоков 0; в каждом блоке ровно одна метка «Решите сами»; полоса — `3px solid var(--accent)` в обеих темах | `test_env113_practice_mode_follows_metadata_practice`, `test_env113_env115_env116_sources_gate_practice_mode_in_render` | **PASS** |
| **ENV-114** решение скрыто целиком: код, выводы (включая изображения и HTML), markdown | До раскрытия в 11 группах: `pre.code` 0, `pre.stream` 0, `img` 0, `iframe` 0, `.solution-body > .markdown` 0, `.plotly` 0; во всём `#app` `img/iframe/plotly` = 0. Приметы решения — 22 строки (по одной на скрытую ячейку; у ячеек 18 и 41 нет строки длиной выше порога — так же, как в тесте), до раскрытия ни одной в `innerText` и в `outerHTML`; «ВАШ КОД» задачи на странице есть (позитивный контроль). Оглавление: 13 ссылок, ни одной на ячейку решения. После раскрытия: 11/11 открыты, код по группам `[2,2,2,2,1,1,2,2,1,0,0]` = 15 = код всех скрытых ячеек (ни потерь, ни дублей), markdown = 9, все 22 приметы на месте, тел пустых 0. Подложенный стенд (в П5 графиков/HTML нет): `image/png` в `solution`, `text/html` в `check`, `![…](figures/…)` в `discussion` — до раскрытия 0 `img`/`iframe`/`plotly`, в разметке нет ни `data:image/png;base64,`, ни таблицы, ни markdown-картинки; после раскрытия своей группы — картинка (пара light/dark), таблица в `srcdoc` iframe, markdown-картинка; остальные группы закрыты и пусты | `test_env113_env114_env115_env116_env117_headless_practice_hides_solutions_and_marks_self_work`, `test_env114_headless_solution_media_stay_hidden_until_revealed`, детекторы `test_env114_env115_detector_is_red_without_browser` / `test_env114_headless_detector_is_red_on_regressed_stand` | **PASS** |
| **ENV-115** тело решения строится при раскрытии, до этого пустое | До раскрытия у всех 11 групп: `.solution-body` — 0 дочерних узлов, `innerHTML.trim().length` 0, текст 0. После клика по своему `summary` группа открывается, тело непустое; после смены темы light→dark все группы остаются открытыми, код решений на месте (перерисовка строит заново) | те же (headless) | **PASS** |
| **ENV-116** один контрол на группу с предупреждающей подписью | В каждой из 11 групп ровно один `summary` (вторых `summary` и вложенных `button/input/select/textarea` — 0), надпись «Показать решение», подпись «решение скрыто — откройте, когда закончите» видна (`display != none`); открытых по умолчанию групп нет; после раскрытия — «Скрыть решение», подпись скрыта. Регрессия: `read.html#l01` и `#p1` — класса `practice` нет, блоков работы и скрытых решений практики 0, прежние `<details class="solution">` на месте и закрыты, код лекции на странице | `test_env113_env115_env116_sources_gate_practice_mode_in_render`, headless-тест | **PASS** |
| **ENV-117** 0 обращений к ядру на странице практики | Сетевой лог CDP за загрузку П5, раскрытие 11 групп и смену тем ×2: 17 запросов, все 17 — http к раздающему бандл источнику, обращений к ядру (`/api/`, `server.json`, `:8765`, `ws://`, `kernel.js`, `widgets.js`, `jupyter-widgets`) — 0; HTTP-сбоев 0, JS-исключений 0. На лекции и неразмеченной практике (`l01`, `p1`) — тоже 0 | headless-тест (`kernel_requests`, `http_failures`, `exceptions`) | **PASS** |

Дополнительно проверено на том же прогоне: «условие задачи пропало» — нет (`ВАШ КОД` и заголовок задания на месте);
`codeBlocks` вне решений = 9 = ожидаемому; светлая и тёмная темы дают разные акценты (`rgb(59,111,212)` / `rgb(111,155,239)`).

## 2. Переименования (было → стало)

Правка — только имена функций и docstring модуля (карта номеров); ни один `assert`, ни одна проверка не изменены — diff:
6 переименованных `def` + вставка абзаца «Нумерация инвариантов» в docstring.

| Было | Стало | Инвариант(ы) |
|---|---|---|
| `test_env08b_practice_mode_follows_metadata_practice` | `test_env113_practice_mode_follows_metadata_practice` | ENV-113 |
| `test_env08b_sources_gate_practice_mode_in_render` | `test_env113_env115_env116_sources_gate_practice_mode_in_render` | ENV-113, 115, 116 |
| `test_env08b_detector_is_red_without_browser` | `test_env114_env115_detector_is_red_without_browser` | ENV-114, 115 |
| `test_env08b_headless_practice_hides_solutions_and_marks_self_work` | `test_env113_env114_env115_env116_env117_headless_practice_hides_solutions_and_marks_self_work` | ENV-113…117 |
| `test_env08b_headless_detector_is_red_on_regressed_stand` | `test_env114_headless_detector_is_red_on_regressed_stand` | ENV-114 |
| `test_env08b_headless_solution_media_stay_hidden_until_revealed` | `test_env114_headless_solution_media_stay_hidden_until_revealed` | ENV-114 |

Подсчёт до/после (`regex '^def test_'` и `'^\s*assert '` по файлу): **тестов 6 → 6, `assert` 88 → 88**.
`pytest --collect-only -q tests/test_ENV08b.py` — 6 тестов, ровно новые имена (§5, «Коллекция имён»).

## 3. Нумерация: что решено и что осталось

1. **Диапазон 113…117** взят в редакции решения бэклога (`IMPROVEMENT-BACKLOG.md` L1315): 113 — блок работы = фаза-точка;
   114 — решение скрыто целиком; 115 — тело строится при раскрытии; 116 — один контрол с подписью; 117 — 0 обращений к ядру.
   Имена тестов проставлены по этой карте; карта вписана в docstring `tests/test_ENV08b.py`.
2. **Расхождение с `specs/ENV-08.md` L243–257 не устранено** — это Д1 зоны архитектора (ревизия 3). В спеке рев. 2 тот же
   диапазон назван иначе (113 структурный … 117 детектор). До ревизии 3 имена тестов соответствуют решению бэклога; после
   ревизии 3 спека должна либо подтвердить эту карту, либо форма переименует тесты по спеке.
3. **Дополнительные проверки (оглавление без решений, регрессия лекций, детектор сокрытия) номеров ENV-124…126 в спеке на
   момент гейта нет** (грепал `specs/ENV-08.md`: 124–126 отсутствуют; архитектор пишет ревизию 3 параллельно). Выдуманных
   номеров я не ставил: оглавление и регрессия лекций живут **внутри** headless-теста ENV-113…117, а два теста-детектора
   названы по инварианту, на нарушении которого краснеют (**ENV-114/ENV-115**) — это отрицательный контроль, а не новый
   инвариант. Если ревизия 3 отдаст им ENV-124…126, переименование механическое:
   `test_env126_detector_is_red_without_browser`, `test_env126_headless_detector_is_red_on_regressed_stand` (число
   проверок при этом не меняется).
4. **`tests/README.md` не тронут:** Д3 просит «занести в `tests/README.md`», но этот файл вне моих границ (мне разрешены
   `tests/test_ENV08b.py`, `env/README.md`, `reports/tester-ENV-08b.md`). Регистрация имён и номеров в `tests/README.md` —
   за форманом/архитектором.

## 4. `env/README.md` (Д4)

- Имя теста приведено к фактическому: `test_ENV08b_practice_mode_follows_metadata_practice` →
  `test_env113_practice_mode_follows_metadata_practice` (раздел «Практики: как выглядит (ENV-08b)»).
- В раздел «Решение скрыто по умолчанию» добавлена честная строка: «Сокрытие — про страницу, не про данные: текст решения
  лежит в `data/<slug>.json` и читается через DevTools, то есть это не защита от подсматривания» (наблюдение 2 ревьюера;
  спеке не противоречит — критерий снимка DOM).
- В абзац «Чего в разметке не хватает…» добавлена ссылка на диапазон: «Проверки — `tests/test_ENV08b.py` (ENV-113…117)».

## 5. Прогоны

| Прогон | Команда | Результат |
|---|---|---|
| Docker, набор формана | `docker run --rm -v "<репозиторий>:/work" -w /work course-tests:latest python -m pytest tests/test_ENV01.py tests/test_ENV08.py tests/test_ENV08b.py tests/test_ENV26.py -q -m "not slow"` | **49 passed, 4 skipped, 2 deselected in 63.26s**, rc 0 (skip'ы — 4 браузерных теста: в образе нет Chrome) |
| Хост с Chrome (исполняемая часть 08b) | `.venv-tests/Scripts/python.exe -m pytest tests/test_ENV08b.py -q` | **6 passed in 17.74s** (браузерные не skip) |
| Коллекция имён | `pytest tests/test_ENV08b.py --collect-only -q` | 6 тестов, имена из §2 |
| Сборка | `python site/build_site.py` | **rc 0**, `env: lessons 24, slides 494` |
| Независимая проверка | `.venv-tests/Scripts/python.exe reports-local/tester-env08b/independent_check.py` | **50 passed, 0 failed, 8.0 s**, rc 0 |

## 6. Хеши

- HEAD: `fb55679a918cc5a58ce9e0cd1bd50cf99e7ca2af` (`fb55679`), ветка `autonomous-merged`; правки рабочего дерева не
  закоммичены (`git status`: `M env/README.md`, `M tests/test_ENV08b.py`, плюс этот отчёт).
- sha256 `tests/test_ENV08b.py`: `b8f604ba2e72d6b6961d63b2acc65c5ad71241cdf99a5a430093f3c7a14fe298`
- sha256 `env/README.md`: `e5fe918d8a5e70df2d97247150419cd2591fc64eb0fadf770ba0a5d49aa9bf09`

## 7. Что не проверено

- **Визуально глазами — ничего:** снимки сняты (`snapshot-*.json`, `media-*.json` — только факты DOM, без PNG), вид по
  пикселям не смотрел (как и ревьюер: `read_image` в этой сессии недоступен). Скриншоты стоит просмотреть человеку.
- **Раскрытие с клавиатуры** (Enter/Space на `summary`) не прогонялось — только клик.
- **Plotly в решении** отдельно не подкладывал: сокрытие проверено на `image/png`, `text/html` и markdown-картинке; plotly
  читается тем же путём `appendSolutionCell` (аргумент — не подложено данных, а не «проверено»).
- **Вложенные `<details>` внутри решения**: для проверки примет после раскрытия их пришлось открыть программно (как и в
  тесте). Поведение «вложенные детали не переживают смену темы» — наблюдение 1 ревьюера, это ENV-06 H, вне ENV-08b.
- **`tests/README.md`** и ревизия 3 спеки — вне моих границ (§3).
- Статистику и тексты ноутбуков не проверял: задача меняет только показ и имена тестов; ноутбуки не тронуты.
