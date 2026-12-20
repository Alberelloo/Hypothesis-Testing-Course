# Тест-отчёт VIS-09d

**Задача:** VIS-09d — (а) автокегль текста при переполнении до N = 24 (`env/js/deck.js`), (б) заголовки
code-стартовых слайдов 02/16 из существующего текста (`env/build.py`); инварианты VIS-100…VIS-104 ·
**Спека:** `specs/VIS-09d.md` (включая Т.7 — уточнение формана) · **Роль:** тестер · **Ветка:** `autonomous-merged` ·
**HEAD на входе:** `24470b6` (учёт формана), реализация — `b615f1d` (круг 1), круг 2 — `5c905a8`; база границ задачи
`START = 10ed737` (родитель `b615f1d`) · **Дата:** 2026-12-20.
**Окружение:** Docker `course-tests:latest` — pytest-прогоны (a) и (c); нативно `.venv-tests\Scripts\python.exe`
(Python 3.13) — браузерные headless Chrome тесты (b), `site/build_site.py` и `design/build_tokens.py --check` (d),
независимые статические проверки (разбор ноутбуков/манифестов, AST, sha256, git). Ничего не устанавливалось,
`--basetemp` не задавался, `test_B13h` не гонялся (`research/`), `test_VIS14.py` в репозитории отсутствует — из
команды (a) исключён. Перед прогонами проверены утечки `python -m http.server 8010` (`Get-CimInstance
Win32_Process`, фильтр по CommandLine): **не найдено**; порт 8765 не трогался.

## Сводка

- **VIS-100…VIS-104 — все PASS. Итог: ALL_PASS.**
- `tests/test_VIS09d.py`: **12 функций-тестов** (10 структурных/контентных + 2 браузерных). Тестер не добавил
  новых функций-тестов, но усилил детекторы (см. «Изменения тестера»): пол 2N только при `.katex` на слайде,
  лестница KaTeX ≥ N, H1/H6 не кандидаты предшествующего ATX, подмена/удаление кандидата title — красные.
- Прогон (a), Docker, 9 файлов (без `test_VIS14.py` — файла нет): **236 passed, 9 skipped in 1428.84s (0:23:48)**
  (`rc=0`; skip — headless Chrome в контейнере: 2 в `test_VIS09d.py`, 6 в `test_VIS09b.py`, 1 в `test_VIS08a.py`).
- Прогон (b), Chrome нативно, `-k browser`: **8 passed, 39 deselected in 286.07s (0:04:46)** (`rc=0`; 2 теста
  `test_VIS09d.py` + 6 `test_VIS09b.py`, включая `test_vis28_29_browser_font_scale_and_overflow_indicator`).
- Прогон (c), Docker, после коммита тестера на чистом дереве: **79 passed, 8 skipped in 215.98s (0:03:35)**
  (`rc=0`; `test_VIS09d.py` — 10 passed + 2 skipped, `test_VIS09b.py` — 6 skipped, `test_VIS09c.py`/`test_VIS13.py` — passed).
- Прогон (d), нативно: `site/build_site.py` — **rc 0**, `env: lessons 24, slides 513`; `design/build_tokens.py
  --check` — **rc 0**, `design/tokens.json: OK`.
- Независимо подтверждено (нативно, скрипты тестера):
  - `site_build/env/manifest.json`: `schema_version 2`, 24 занятия, `sum(slides) = 513`, `sum(deck_slides) = 500`;
    l02 — 30 слайдов чтения / 20 колоды, l16 — 19 / 16;
  - заголовки колоды: l02 n19 `Итоги`; l16 n11 `Визуализация и интерпретация графиков` (= n10), n13 `Пример:
    корпус A/B-тестов компании` (= n12), n14 `Что получилось`, n15 `Эффект малых исследований`;
  - все 24 ноутбука побайтно равны базе `ad3ad99` (разметка `metadata.slideshow` не менялась — 24/24);
  - 24 манифеста фигур: единый `tool_sha256 = 25a05e1ee5961279a49880c1b3e598978f7e0bab10c3c70657375ed8de571cfa`
    (`25a05e1e…1cfa`); `figures/build.py`, `TOOL_FILES` (9 файлов) не в диффе;
  - реализационный дифф `10ed737..b615f1d` — 9 путей, все ⊆ «Разрешённых путей» спекы; `env/css/app.css` не
    менялся; ноутбуки, `figures/**`, `design/**`, ADR, бэклог, `docs/PROGRESS.md` — не в диффе.

## По инвариантам

### VIS-100 (а): автокегль не ниже N — PASS

| Что проверено | Тест (`tests/test_VIS09d.py`) | Вердикт |
|---|---|---|
| `autoShrink()`/`contentOverflow()` есть; вызов в `renderSlide()` до `.deck-overflow` и до замера; уменьшаются только `--slide-font-title/lead/body` (порядок `SHRINK_VARS`), `--slide-font-caption` не трогается; `setProperty` только по этим трём; `SHRINK_STEP == 4`; формула `Math.max(floor, defaults[name] - SHRINK_STEP * s)`; `removeProperty` до первого замера; фигуры/`stage`/`layout`/`img`/размеры не трогаются; нет `fontSize`, нет px-литералов в `deck.js`; нет `overflow: hidden/clip`; CSS слайдового блока — все `font-size` = `var(--slide-*)` | `test_inv_vis100_autoshrink_structure_and_floor` (`:324`), `_vis100_problems` (`:211`) | PASSED (a) |
| Лестница из токенов: `value(s) = max(N, дефолт − 4·s)`, ни одной ступени < N, последняя = N; `N = slide.font.min` из `design/tokens.json` (литерала N в ожиданиях нет) | там же + `_ladder_probe_js` (`:292`) | PASSED (a) |
| Пол 2N на KaTeX: выражение `name === '--slide-font-title' && hasKatex ? min * 2 : min`; `hasKatex = !!canvas.querySelector('.katex')` (пол привязан к наличию KaTeX на слайде); лестница KaTeX: title ≥ 2N (= 48), lead/body до N, все ступени ≥ N | `:324` + `_katex_ladder_js` (`:310`) | PASSED (a) |
| Детекторы: снятый clamp (ступень < N), снятый пол KaTeX, пол 2N для всех слайдов (`hasKatex = true`), caption в списке, нет `removeProperty`, литерал `24px`, `overflow: hidden` в CSS, `font-size`-литерал в CSS — каждый мутант красный | `test_inv_vis100_detectors_...` (`:345`) | PASSED (a) |
| VIS-28 (Docker, структурный): все `font-size` слайдового блока = `var(--slide-*)`, токены ≥ N — не менялся | `test_VIS09b.py::test_vis28_every_slide_font_size_is_token_at_least_n` | PASSED (a) |
| VIS-28 (браузер): computed `minSize ≥ N × k` (−0.5), `overflow != hidden`, `indicator == True` на самом длинном текстовом слайде с формулой (l11 n5); мутанты видимого мелкого текста/hidden | `test_VIS09b.py::test_vis28_29_browser_font_scale_and_overflow_indicator`, `test_vis28_browser_visible_text_mutant_and_hidden_mutant` | PASSED (b) |
| VIS-100 (браузер, стенд): у выбранного слайда с KaTeX `minSize ≥ N × k`, `indicator == True`, `overflow != hidden`, `katex > 0`; факты: `body 24px`, `title 48px`, `minSize 24`, `k = 0.666667` | `test_inv_vis100_browser_font_floor_on_overflow_slide` (`:836`) | PASSED (b) |
| `tests/test_VIS09b.py` (VIS-28/29 и др.) не ослаблен: в диффе только hunk VIS-72 (title), VIS-28/29 не тронуты | `git diff 10ed737..b615f1d -- tests/test_VIS09b.py` | PASS |

**Оценка пола 2N на KaTeX (строго).** Т.1 спеки прямо говорит «заголовок (`.deck-title`/`h1-h3`) и KaTeX
(`.katex`) уменьшаются через `--slide-font-title`» до 24. Реализация делает это не до конца: на слайдах с
KaTeX нижний пол `--slide-font-title` — `2N = 48`, иначе `N = 24`. Это **отступление от буквы Т.1**, но оно
не ослабление: `env/css/app.css` не менялся (`.deck-canvas .katex { font-size: var(--slide-font-title) }`,
app.css:216), а KaTeX-скрипты (`.mtight`) — `0.5em` от `.katex`. Браузерный VIS-28 (не правился) требует
`minSize ≥ N × k`; при `k = 1` (окно ≥ холста) это `.mtight ≥ 24` ⇒ `.katex ≥ 48 = 2N`. При `title = 24`
скрипты дали бы `12 < N×k = 16` (k = 0.6667) — VIS-28 красный. То есть Т.1 «title до 24» и VIS-28-browser
несовместимы на слайдах с KaTeX; изменение выбирает VIS-28 (запрет ослаблять тесты) и сохраняет
«ни одна ступень < N»: на KaTeX title ≥ 48 ≥ N, lead/body ≥ N. Пол действует **только при KaTeX**: факт
браузерного замера — на не-KaTeX слайдах title опускается до 24 (`l02 n1, n9, n18`: body 24, title 24,
indicator True), на KaTeX — 48 (`l02 n8/n11/n12/n14/n15/n16`, `l16 n14`). Структурный детектор `hasKatex =
true` красный. Следствие для прогноза спеки: `l16 n14` (формулы) остался переполненным (`body 24/title 48`,
см. VIS-101) — в спеке ожидалось «влезает»; это зафиксировано кодером в отчёте и `env/README.md`, не замазано.

### VIS-101: переполнение после (а) ⊆ прежнего, пометка только при N — PASS

| Что проверено | Тест | Вердикт |
|---|---|---|
| `contentOverflow()` — прежняя формула в координатах холста: `child.offsetTop + child.offsetHeight`, `contentBottom > body.clientHeight + 1`, `body.scrollHeight > body.clientHeight + 1`, `canvas.scrollHeight > canvas.clientHeight + 1`; нет `transform`/`scale(`/`getBoundingClientRect`; `autoShrink` не трогает `figure`/`img`/`stage`/`layout`/`scale`/`style.height/width` | `test_inv_vis101_content_overflow_measurement_and_figures_not_scaled` (`:420`), `_vis101_problems` (`:391`) | PASSED (a) |
| Детекторы: замер через `getBoundingClientRect`/`scale`, потерянный терм `canvas.scrollHeight`, масштабирование фигуры — красные | `test_inv_vis101_detectors_...` (`:427`) | PASSED (a) |
| Браузер 02/16: после (а) множество `.deck-overflow` ⊆ `PRE_OVERFLOW`; на каждом переполненном `--slide-font-body == N`; на слайдах из `PRE_OVERFLOW`, которые влезли, `N ≤ body ≤ дефолт`; на не-переполнявшихся вовсе — `body == 36`, `title == 64` (сброс `removeProperty` работает); `minSize ≥ N × k`, `overflow != hidden`; факты пишутся в `site_out/vis09d/browser-overflow-facts.json` (ignored) | `test_inv_vis101_browser_pilots_overflow_subset_and_n` (`:868`) | PASSED (b) |

**Факт переполнения (headless Chrome, 1280×900, `k = 0.666667`, перепроверено в прогоне (b)):**

| Урок | До (а), Ф.9 | После (а) | Влезли благодаря автокеглю |
|---|---|---|---|
| l02 | 10: `{1,8,9,11,12,14,15,16,18,19}` | **9**: `{1,8,9,11,12,14,15,16,18}` | n19: body 28px, title 56px |
| l16 | 2: `{13,14}` | **1**: `{14}` | n13: body 28px, title 56px |

- На всех оставшихся переполненных `--slide-font-body = 24px` (N исчерпан): l02 — n1, n8, n9, n11, n12, n14,
  n15, n16, n18; l16 — n14 (title 48px — пол KaTeX). На не-переполнявшихся (например, l02 n0, n2, n10, n13;
  l16 n0, n2, n10, n11, n12, n15) — тело 36px, заголовок 64px: сброс переменных между рендерами работает.
- **Оценка остаточных:** 9 (02) и 1 (16) — это факт, а не «0»; цель спеки — «сократить, не 0»; прогноз
  «02: 8–9, 16: 1» выполнен (02 10→9, 16 2→1). Остаточные зафиксированы в отчёте кодера, `env/README.md`
  (механизм и условие пометки), `browser-overflow-facts.json` и здесь; тест проверяет `⊆ PRE_OVERFLOW` и
  «body == N на помеченных», а не подгоняет список. Расхождение с прогнозом по l16 n13 (спека ожидала
  «остаётся ~8 px», факт — влез за счёт уменьшения заголовка до 56px) — в сторону улучшения, инвариант
  «⊆ прежнего» соблюдён.
- **Честная граница проверки:** «фигуры не масштабируются» подтверждено структурно (код `autoShrink` не
  касается фигур/размеров) и тем, что `env/css/app.css` не менялся; попиксельного замера размеров фигур
  до/после в браузерном тесте нет.

### VIS-102 (б): заголовки code-стартовых слайдов из существующего текста — PASS

| Слайд | Было | Стало | Источник / правило | Проверено |
|---|---|---|---|---|
| l02 n19 | «Слайд 20» | **Итоги** | cell i=110 `\n### Итоги` — ATX relaxed | `title ⊆ source`; PASSED (a) |
| l16 n11 | «Слайд 12» | **Визуализация и интерпретация графиков** | i=52 `## …` — предш. ATX H2 (от cell 57, шаг 5) | то же |
| l16 n13 | «Слайд 14» | **Пример: корпус A/B-тестов компании** | i=58 `## …` — предш. ATX H2 (от cell 61, шаг 3) | то же |
| l16 n14 | «Слайд 15» | **Что получилось** | i=62 `**Что получилось.**` — bold-лид (точка снята) | то же |
| l16 n15 | «Слайд 16» | **Эффект малых исследований** | i=67 `### …` — предш. ATX H3 (от cell 68, шаг 1) | то же |

- Тест `test_inv_vis102_titles_from_existing_text` (`:461`): все 5 — из таблицы Т.2, ни один не «Слайд N»;
  для каждого слайда 02/16 (20 и 16) `title == build._deck_slide_title(...)` и (кроме fallback) `title` —
  подстрока **сырого** markdown-`source` какой-то ячейки ноутбука; уже-ATX заголовки не изменились
  (`_slide_title` от базы == title); `_deck_marked_slides` использует `_deck_slide_title`, не `_slide_title`;
  чтение по-прежнему `s['title'] = _slide_title(...)`; `_slide_title`/`_atx_title` AST-равны базе `10ed737`.
- Правило детерминировано и проверено на синтетике (`test_inv_vis102_detectors_rule_order_window_and_source`,
  `:528`): приоритет ATX relaxed → bold-лид → предшествующий ATX H2–H4 → «Слайд N+1»; `DECK_TITLE_WINDOW == 8`
  (H2 на расстоянии 8 найден, 9 — нет); bold-лид `**…**`/`__…__`, хвостовой `.:;!?` снимается; H5/H1/H6 не
  кандидаты предшествующего ATX, H4 — кандидат; H1 на самом слайде допустим (ATX relaxed H1–H6); «чужой»
  заголовок вне source красный; подмена/удаление кандидата (меняется/удаляется markdown-ячейка) — красные.
- Дубли n11 = n10 и n13 = n12 — осознанное следствие правила (Т.2), зафиксировано в отчёте кодера и спеке;
  не «Слайд N», не второй текст.

**Ре-бейзлайн стражей (не ослаблен):**

- `tests/test_VIS09c.py`: изменены ровно две функции (по диффу `10ed737..b615f1d` и проверке VIS-13):
  `_expected_title` (VIS-31) и строка VIS-78 в `_vis78_problems` (`build._slide_title` →
  `build._deck_slide_title`). Новая `_expected_title` = `build._deck_slide_title(...)` и для не-fallback
  дополнительно требует `title` подстрокой source markdown-ячейки (иначе None → проблема VIS-31);
  `_vis31_problems`/`_vis31_number_problems` (в т.ч. числа `0.01237`/`57.4` в колоде) не тронуты.
- `tests/test_VIS09b.py`: в VIS-72 заменён только title-цикл: ожидание `build._deck_slide_title(...)` +
  подстрока source; проверки `cells`/`role`/`source` не тронуты (в диффе один hunk).
- `test_VIS09c.py::test_inv_vis31...` (числа 0.01237/57.4), VIS-77/78/82/83, `test_VIS09b.py` VIS-72 —
  **PASSED** в прогоне (a). «Без второго текста» усилено проверкой подстроки, не ослаблено.

### VIS-103: чтение/колода не задеты — PASS

- `test_inv_vis103_reading_deck_and_notebooks_untouched` (`:588`): `schema_version == 2`, 24 занятия,
  `sum(slides) == 513`, `sum(deck_slides) == 500`, 02 — 20 слайдов / 16 — 16, `manifest.deck_slides ==
  len(data.deck.slides)`, ноутбуки 02/16 sha256 == базе `START = 10ed737` — PASSED (a).
- Независимо: `site_build/env/manifest.json` — 513/500, l02 20, l16 16, schema 2; все 24 ноутбука побайтно
  равны `ad3ad99` (и `10ed737`) → `metadata.slideshow` байт-равен базе 24/24; `env/css/app.css` не в диффе.
- `test_AI_core_untouched.py` не менялся (нет в диффе), PASSED (a) без нового слоя; VIS-77/78/82/83 (09c) и
  VIS-79 (`test_VIS13.py`) PASSED (a).
- **VIS-13 allowlist:** `tests/test_VIS13.py` (круг 2, `5c905a8`):
  `VIS09C_VIS09D_FNS = {'_expected_title', '_vis78_problems'}` — ровно две функции; `vis106_unchanged_problems`
  пропускает их наряду с `VIS09C_REBASELINE_FNS` (VIS-79/82); новый
  `test_vis106_vis09d_title_fns_allowed_but_vis80_vis83_guarded` проверяет: множество разрешённых == этим двум,
  изменённые функции `tests/test_VIS09c.py` относительно коммита спеки VIS-13 == `VIS09C_REBASELINE_FNS |
  VIS09C_VIS09D_FNS`, мутанты этих двух — зелёные, мутанты `test_inv_vis80_ai_core_layer`,
  `_vis83_reading_problems`, `test_inv_vis83_reading_marked_equals_auto` — красные; **VIS-80/83 не ослаблены**.
- **VIS-107 `_closing_commit`:** теперь берёт последний коммит с темой `VIS-13:`, меняющий
  `tests/test_VIS13.py`; коммит другой задачи (VIS-09d круг 2, тема `VIS-09d:`) закрывающим не считается;
  детектор `test_vis107_detector_foreign_commit_touching_test_not_closing` (синтетическая история) PASSED.
  **Оценка:** это не ослабление границы VIS-13 — она по-прежнему считается до собственного закрывающего
  коммита с темой `VIS-13:`, а `VIS-80/83` и VIS-99 защищены отдельными сравнениями с коммитом спеки;
  изменение лишь не даёт чужому коммиту, коснувшемуся файла теста, переопределить границу. Компромисс: сами
  `_expected_title`/`_vis78_problems` после allowlist не сравниваются с базой VIS-13, но их поведение
  проверяют VIS-31/72/78/09d. `tests/test_VIS13.py` — единственное изменение VIS-09d в этом файле (по Т.7);
  остальные проверки VIS-105…VIS-108 и `tests/test_ENV01.py` (без новых строк сверх блока VIS-09d) не тронуты.

### VIS-104: границы 09d — PASS (с оговоркой по указанному диапазону)

- **Реализационный дифф `10ed737..b615f1d`** (START = родитель коммита, добавившего `tests/test_VIS09d.py`) —
  9 путей: `env/README.md`, `env/build.py`, `env/js/deck.js`, `reports/coder-VIS-09d.md`, `tests/README.md`,
  `tests/test_ENV01.py`, `tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `tests/test_VIS09d.py`. Все ⊆
  «Разрешённых путей» спекы; путей из «Не входит» нет; `env/css/app.css` не менялся; ноутбуки, `figures/**`,
  `design/**`, `specs/**` (кроме самой спеки, закоммиченной отдельно), ADR, бэклог/PROGRESS — не в диффе;
  `tool_sha256` 24 манифестов = `25a05e1e…1cfa` (TOOL_FILES не тронуты).
- `test_inv_vis104_boundary_task_diff_within_allowed` (`:669`), `test_inv_vis104_detector_lists` (`:687`),
  `test_inv_vis104_detector_synthetic_history` (`:735`) — PASSED (a); проверка обязательных путей
  (`tests/test_VIS09d.py`, `env/js/deck.js`, `env/build.py`) и подстроки темы `VIS-09d:` — на месте.
- **Оговорка к диапазону `68ed8f2..5c905a8` / `68ed8f2..HEAD`, указанному в задании:** он шире диффа задачи и
  включает чужие/учётные коммиты: `10ed737` (VIS-14: `IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`) и
  `24470b6` (учёт формана: бэклог, PROGRESS, `specs/VIS-08b.md`, `specs/VIS-14.md`, `specs/VIS-09d.md`, +4 строки
  `ALLOWED_RX` для VIS-14/VIS-08b в `tests/test_ENV01.py`), а также `5c905a8` (`tests/test_VIS13.py` — разрешён
  Т.7; `reports/coder-VIS-09d.md` — разрешён). Вне учётных/соседних коммитов задача чиста; VIS-104 по спеке
  считает `START..<закрывающий>` = `10ed737..b615f1d`.
- **Несоответствие спеке (для ревьюера):** Т.7 разрешает VIS-09d менять `tests/test_VIS13.py` (ровно
  allowlist), но список `ALLOWED_RX`/`FORBIDDEN_RX` в `tests/test_VIS09d.py` не обновлён: `tests/test_VIS13.py`
  в `FORBIDDEN_RX`. Граничный тест этого не видит, потому что его окно закрывается коммитом `b615f1d`
  (первый коммит с `tests/test_VIS09d.py`), а круг 2 `5c905a8` — после. Тестер файл не правил (прямого
  нарушения VIS-104 в окне задачи нет); если ревьюер потребует включить круг 2 в границу — нужно решение
  формана/архитектора об обновлении списка (и детектора списков).

## Прогоны

### (a) Docker, 9 файлов, `-m "not slow"`

Команда (без `tests/test_VIS14.py` — файла нет; `test_B13h` не гонялся):
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09d.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_VIS09a.py tests/test_ENV68.py tests/test_ENV01.py tests/test_AI_core_untouched.py tests/test_VIS08a.py tests/test_VIS13.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis09d-t-a.log`; дословные последние строки:
```
..........ss.............................ssssss......................... [ 29%]
........................................................................ [ 58%]
........................................................................ [ 88%]
..s..........................                                            [100%]
=========================== short test summary info ============================
SKIPPED [2] tests/test_VIS09d.py:717: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [6] tests/test_VIS09b.py:1615: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [1] tests/test_VIS08a.py:720: build.py --verify требует docker-образа
236 passed, 9 skipped in 1428.84s (0:23:48)
RC=0
```
(Это прогон на дереве кодера `24470b6` до добавлений тестера; в составе: `test_VIS09d.py` — 10 passed,
2 skipped; `test_VIS13.py` — 15 passed; `test_ENV01.py`, `test_AI_core_untouched.py` и прочие — passed.)

### (b) Chrome нативно, `-k browser`

Команда:
```
.venv-tests\Scripts\python.exe -m pytest tests/test_VIS09d.py tests/test_VIS09b.py -k "browser" -q -p no:cacheprovider -rfE
```
Лог `%TEMP%\vis09d-t-b.log`; дословные последние строки:
```
........                                                                 [100%]
8 passed, 39 deselected in 286.07s (0:04:46)
RC=0
```
Проверка выбрала 8 тестов: `test_VIS09d.py::test_inv_vis100_browser_font_floor_on_overflow_slide`,
`test_inv_vis101_browser_pilots_overflow_subset_and_n`, 6 браузерных `test_VIS09b.py` (включая
`test_vis28_29_browser_font_scale_and_overflow_indicator` и мутант VIS-28). Факты замера — в
`site_out/vis09d/browser-overflow-facts.json` (ignored): l02 overflow `{1,8,9,11,12,14,15,16,18}`, l16 — `{14}`;
`minSize = 24` на переполненных, `k = 0.666667`.

### (c) После коммита тестера, Docker, чистое дерево

Команда (чистое дерево; `git status --short` — только untracked `research/`; прогон выполнен сразу после коммита
с `tests/test_VIS09d.py`/`tests/README.md`, последующее уточнение текста этого отчёта на состав тестов не влияет):
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09d.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_VIS13.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis09d-t-c.log`; дословные последние строки:
```
..........ss.............................ssssss......................... [ 82%]
...............                                                          [100%]
=========================== short test summary info ============================
SKIPPED [2] tests/test_VIS09d.py:763: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [6] tests/test_VIS09b.py:1615: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
79 passed, 8 skipped in 215.98s (0:03:35)
RC=0
```

### (d) Нативно: сборка сайта и токены

```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
rc=0

.venv-tests\Scripts\python.exe design\build_tokens.py --check
design/tokens.json: OK
rc=0
```
Лог — `%TEMP%\vis09d-t-d.log`.

## Изменения тестера

| Файл | Изменение |
|---|---|
| `tests/test_VIS09d.py` | Усилены детекторы: (1) `_vis100_problems` требует, что пол 2N привязан к `canvas.querySelector('.katex')`; (2) `_katex_ladder_js` + проверки «лестница KaTeX: title ≥ 2N, lead/body до N, все ступени ≥ N»; (3) мутант `hasKatex = true` (пол для всех слайдов) — красный; (4) переименован `test_inv_101_…` → `test_inv_vis101_…`; (5) VIS-102-детекторы: H1/H6 не кандидаты предшествующего ATX, H1 на слайде допустим, подмена/удаление кандидата — красные. Ожидания не ослаблены; число функций-тестов — 12. |
| `tests/README.md` | В строку истории VIS-09d добавлена фраза о детекторах тестера. |
| `reports/tester-VIS-09d.md` | этот отчёт. |

Не правились: `env/**`, `tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `tests/test_VIS13.py`,
`tests/test_ENV01.py`, `specs/**`, ADR, бэклог, `docs/PROGRESS.md`, ноутбуки, `figures/**`, `design/**`.

## Расхождения

1. **Отступление от Т.1 (пол 2N на KaTeX).** Т.1: title/KaTeX уменьшаются до 24; реализация: на слайдах с
   KaTeX пол title = 2N = 48. Причина — неослабленный браузерный VIS-28 (`minSize ≥ N × k`, `.mtight = 0.5em`);
   при title 24 скрипты дают 12 < 16. Все ступени ≥ N; пол только при `.katex` (факт: не-KaTeX слайды
   опускаются до title 24). Следствие: l16 n14 остаётся переполненным (body 24/title 48) — прогноз спеки
   «влезает» не подтвердился; VIS-101 ⊆ PRE_OVERFLOW соблюдён. Не ослабление тестов; требует решения
   ревьюера/формана, обновлять ли букву Т.1 (спека — не тестер).
2. **l16 n13 (forest) влез** вопреки прогнозу спеки («остаётся ~8 px»): заголовок уменьшился до 56px, тело
   до 28px; факт `body 28/title 56`, `minSize 24`. В пределах `⊆ PRE_OVERFLOW`.
3. **Диапазон `68ed8f2..5c905a8` / `..HEAD`** включает чужие/учётные коммиты (`10ed737` VIS-14,
   `24470b6` учёт формана) и `tests/test_VIS13.py` (разрешён Т.7); дифф самой задачи `10ed737..b615f1d` —
   9 разрешённых путей. См. VIS-104.
4. **Т.7 и списки VIS-104:** `ALLOWED_RX`/`FORBIDDEN_RX` в `tests/test_VIS09d.py` не содержат
   `tests/test_VIS13.py` (Т.7 разрешает его для VIS-09d), но окно VIS-104 закрывается до круга 2; тест
   зелёный. Замечание на будущее/ревьюеру.
5. **`ALLOWED_RX` в `tests/test_ENV01.py`:** блок VIS-09d — ровно 4 строки (specs + test + reports + cycles);
   `^specs/VIS-09d\.md$` была добавлена коммитом спеки, кодер добавил 3. Позже `24470b6` (учёт формана)
   добавил туда 4 строки для VIS-14/VIS-08b — вне диффа задачи. ENV-01 PASSED (a).
6. **`test_VIS14.py` отсутствует** — исключён из команды (a); в отчёте отмечено.
7. **Прогноз переполнения** (Т.1 «Математическая корректность») — оценка; факт замерен браузером (b):
   02 10→9, 16 2→1. Остаточные честно задокументированы в отчёте кодера, `env/README.md` и здесь.
8. **Именование** `test_inv_101_…` → `test_inv_vis101_…` (тестер) — косметика для единообразия ID в имени.

## Итог

**ALL_PASS.** VIS-100 — PASS (структурно + детекторы + браузер; VIS-28 Docker/browser зелёные; пол 2N на
KaTeX — задокументированное отступление от Т.1 ради неослабленного VIS-28; лестница ≥ N); VIS-101 — PASS
(02 10→9, 16 2→1, `⊆ PRE_OVERFLOW`, пометка только при body = N, сброс работает; остаточные 9/1
задокументированы); VIS-102 — PASS (5 заголовков, title ⊆ source, `_slide_title` не менялся, детекторы
красные, VIS-72/31/78 не ослаблены); VIS-103 — PASS (513/500, 20/16, schema 2, ноутбуки 24/24 байт-равны,
`test_AI_core_untouched` без слоя, VIS-13 allowlist ровно `_expected_title`/`_vis78_problems`, VIS-80/83
защищены, `_closing_commit` не ослабляет границу); VIS-104 — PASS (дифф задачи 9 путей ⊆ разрешённых,
`tool_sha256` 24 = `25a05e1e…1cfa`, TOOL_FILES не тронуты; оговорки по диапазону и Т.7 — выше). Провалов нет.

## Круг 3 (FIX Б-1) — VERDICT

**Вход:** FIX ревьюера (`reports/reviewer-VIS-09d.md`, Б-1), реализация VIS-09d — `b615f1d`, круг 2 — `5c905a8`,
тестер (круг 2) — `6ec86c1`, отчёт ревьюера — `5e71809`, круг 3 кодера — `713c5dc` (`tests/test_VIS09d.py` и
`reports/coder-VIS-09d.md`), уточнение спеки — `96aad72`; HEAD на входе — `8cb290a` (VIS-14, тема `VIS-14:` в окно
VIS-104 не входит). **Дата:** 2026-12-20. **Окружение:** Docker `course-tests:latest` — прогоны (a), (b) и быстрый
прогон VIS-104; нативно `.venv-tests` — `site/build_site.py` (c), статические/AST/git-проверки. Утечек
`python -m http.server 8010` не было (`Get-CimInstance Win32_Process`, порт 8010 не слушается), 8765 не трогался;
`--basetemp` не задавался; `research/` не трогалась, `test_B13h` не гонялся; ничего не устанавливалось.

### Б-1: что проверено (все пункты — PASS)

| Требование Б-1 | Проверка | Результат |
|---|---|---|
| `713c5dc` — только тест + отчёт | `git show --stat 713c5dc` | `tests/test_VIS09d.py` (+192/−17) и `reports/coder-VIS-09d.md` — иных путей нет; VIS-100…103-тесты не тронуты |
| `ALLOWED_RX` содержит `^tests/test_VIS13\.py$`; `FORBIDDEN_RX` его не банит | импорт `tests/test_VIS09d.py` (нативно) | `r'^tests/test_VIS13\.py$' in ALLOWED_RX` — True; `outside_allowed(['tests/test_VIS13.py']) == []`, `in_forbidden(...) == []`; `env/css/app.css` — allowed; `figures/runner.py`, ноутбук 02, `env/manifest.json` — forbidden/outside |
| Детектор списков: `tests/test_VIS13.py` в allowed, не в banned | `test_inv_vis104_detector_lists` (Docker) | PASSED; при удалении строки из `ALLOWED_RX` `outside_allowed(['tests/test_VIS13.py']) == ['tests/test_VIS13.py']` (try/finally восстанавливает список) — красный |
| Окно = коммиты задачи (`^VIS-09d:`), учётные игнорируются | воспроизведение `_task_commits`/`_task_paths`/`_closing_commit` на репозитории | коммиты задачи: **`b615f1d`, `5c905a8`, `6ec86c1`, `5e71809`, `713c5dc`** (после этого коммита тестера — ещё и он); учётные `24470b6` (бэклог, PROGRESS, `specs/VIS-08b.md`, `specs/VIS-14.md`, `specs/VIS-09d.md`, `tests/test_ENV01.py`) и `96aad72` (только спека) — `set(paths) ⊆ ACCOUNTING_PATHS` → пропущены; `8cb290a` (VIS-14) — не тема `VIS-09d:` → не входит |
| Учётный `24470b6` не в диффе задачи; `tests/test_VIS13.py` в диффе | `_task_paths` (12 путей) | `env/README.md`, `env/build.py`, `env/js/deck.js`, `reports/{coder,reviewer,tester}-VIS-09d.md`, `tests/README.md`, `tests/test_ENV01.py`, `tests/test_VIS09b.py`, `tests/test_VIS09c.py`, `tests/test_VIS09d.py`, `tests/test_VIS13.py`. Четырёх учётных путей `24470b6` (`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `specs/VIS-08b.md`, `specs/VIS-14.md`) нет; `tests/test_ENV01.py` — из `b615f1d` (разрешён), `specs/VIS-09d.md` — из спеки/уточнения |
| Закрывающий — последний коммит темы `VIS-09d:`, меняющий `tests/test_VIS09d.py` | `_closing_commit` | на входе — `713c5dc` (не `5e71809`-отчёт и не учётный); после этого коммита — коммит тестера |
| `test_inv_vis104_boundary_task_diff_within_allowed` зелёный | прогон (a) Docker | PASSED (в составе 104 passed) |
| Не ослаблено: мутант «коммит задачи с `figures/runner.py`» → красный | независимый прогон `_task_paths`/`in_forbidden`/`outside_allowed` на синтетической истории (`%TEMP%\vis09d-r3-mutants.py`) и `test_inv_vis104_detector_synthetic_history` (Docker) | мутант входит в `_task_commits`; `in_forbidden == ['figures/runner.py']`, `outside_allowed == ['figures/runner.py']` — красный |
| Не ослаблено: мутант «учётный коммит, меняющий не только учётные пути» → красный | там же | коммит `VIS-09d: учёт` с `IMPROVEMENT-BACKLOG.md` + `figures/runner.py` НЕ пропущен (`acc in _task_commits` — True); `figures/runner.py` ∈ `in_forbidden` и `outside_allowed` — красный |
| `tests/test_VIS13.py` вне allowed → красный (детектор) | прямое удаление rx из `ALLOWED_RX` + `test_inv_vis104_detector_lists` | `outside_allowed(['tests/test_VIS13.py']) == ['tests/test_VIS13.py']`; в тесте — PASSED |

### Найденный и исправленный тестером дефект теста круга 3 (не ослабление)

1. **Дубль определений в `tests/test_VIS09d.py`: `_synthetic_repo` (дважды) и `test_inv_vis104_detector_synthetic_history`
   (дважды).** Кодер вставил новый блок *перед* старым, а старый не удалил: вторая (старая) функция перекрывала
   новую, поэтому pytest выполнял старый синтетический тест, а новые кейсы (окно по теме, закрывающий, учётные
   коммиты, мутанты) **фактически не запускались** — этим объясняется «зелёный» прогон кодера. Старые дубли
   удалены; новый синтетический тест теперь исполняется (Docker: `tests/test_VIS09d.py -k vis104` → `3 passed,
   9 deselected in 9.38s`).
2. После удаления дубля новый синтетический тест упал на двух собственных слишком узких ожиданиях (они не
   ослабляют проверку, а исправляют её под факты):
   - полный дифф `spec..HEAD` включает и учётные пути коммита-«учёта» (они forbidden по общим спискам), поэтому
     `in_forbidden(_paths(spec, 'HEAD')) == ['figures/runner.py']` ложно; исправлено на: `figures/runner.py`
     в полном диффе и `set(in_forbidden(full)) - ACCOUNTING_PATHS == {'figures/runner.py'}`, а в диффе задачи
     `figures/runner.py` отсутствует;
   - в мутанте «учёт + `figures/runner.py`» пути содержат также `IMPROVEMENT-BACKLOG.md`, поэтому точное
     равенство `['figures/runner.py']` ложно; исправлено на: мутант не пропущен `_task_commits` и
     `figures/runner.py` ∈ `in_forbidden`/`outside_allowed`.
   Окно/фильтрация коммитов, граничный тест и детектор списков не тронуты; проверки мутантов сохранены.
3. `tests/test_VIS09d.py` после исправлений — 12 функций-тестов (10 структурных + 2 браузерных), как и в круге 2.

### VIS-100…VIS-103 — не менялись (PASS)

- AST-сверка `6ec86c1` → `713c5dc`: изменены/добавлены только VIS-104-функции (`_closing_commit`, `_commit_paths`,
  `_commit_subject`, `_task_commits`, `_task_paths`, `banned_effective`, `_implementation_commit` — только docstring,
  `test_inv_vis104_boundary_task_diff_within_allowed`, `test_inv_vis104_detector_lists`, синтетический тест);
  `_vis100_problems`, `_vis101_problems`, `_vis102_problems`, `_ladder_probe_js`, `_katex_ladder_js` и все
  `test_inv_vis100…103_*` (структурные, детекторные, браузерные) — **SAME** (побайтно по AST).
- Пол 2N на KaTeX задокументирован в спеке (уточнение формана, `96aad72`, Т.1); детекторы круга 2 (`hasKatex`,
  лестница KaTeX, мутанты) не ослаблены.
- Детекторы тестера (`6ec86c1`) не ослаблены: правки круга 3 — только VIS-104-блок.

### Прогоны (дословно)

#### (a) Docker, 5 файлов, `-m "not slow"`

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09d.py tests/test_VIS13.py tests/test_ENV01.py tests/test_VIS09b.py tests/test_VIS09c.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis09d-t3-a.log`; последние строки:
```
..........ss............................................................ [ 64%]
.........ssssss.........................                                 [100%]
=========================== short test summary info ============================
SKIPPED [2] tests/test_VIS09d.py:898: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
SKIPPED [6] tests/test_VIS09b.py:1615: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
104 passed, 8 skipped in 204.10s (0:03:24)
RC=0
```
(В составе: `test_VIS09d.py` — 10 passed, 2 skipped; `test_VIS13.py` — 15 passed; `test_ENV01.py` — passed;
`test_VIS09b.py`, `test_VIS09c.py` — passed/skip.)

#### (b) Docker, после коммита, чистое дерево

Команда:
```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest python -m pytest tests/test_VIS09d.py tests/test_VIS13.py -q -m "not slow" -p no:cacheprovider -rfEs
```
Лог `%TEMP%\vis09d-t3-b.log`; последние строки:
```
..........ss...............                                              [100%]
=========================== short test summary info ============================
SKIPPED [2] tests/test_VIS09d.py:898: нет headless-браузера (Chrome/Edge/Chromium): проверка структурная, браузерная пропущена
25 passed, 2 skipped in 76.79s (0:01:16)
RC=0
```
(Прогон после коммита тестера `5882e34`; `test_VIS09d.py` — 10 passed, 2 skipped (VIS-104-тесты, в т.ч. синтетический,
прошли на закоммиченном окне; закрывающий — коммит тестера), `test_VIS13.py` — 15 passed. В рабочем дереве оставался
только посторонний незакоммиченный `tests/test_VIS14.py` параллельного тестера VIS-14 — к VIS-09d не относится,
в команду (b) не входит; файлы VIS-09d на момент прогона закоммичены.)

#### (c) Нативно: сборка сайта

```
$env:PYTHONUTF8='1'; .venv-tests\Scripts\python.exe site\build_site.py
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 513
RC=0
```
Лог `%TEMP%\vis09d-t3-c.log`.

### Итог круга 3

**Б-1 закрыт: VIS-104 — PASS.** Окно VIS-104 считается по коммитам темы `VIS-09d:` без учётных коммитов формана
(`24470b6`, `96aad72`), `tests/test_VIS13.py` разрешён и в списках, и в граничном тесте (круг 2 покрыт), учётные
пути в дифф задачи не входят; мутанты «коммит задачи с `figures/runner.py`» и «учётный коммит с неучётным путём»
красные, детектор `tests/test_VIS13.py` вне allowlist красный. Замечание ревьюеру: синтетический тест кодера был
перекрыт дублем и не исполнялся — исправлено тестером (удалены дубли, уточнены два ожидания самого синтетического
теста, логика окна/мутантов не изменена). VIS-100…VIS-103 — без изменений, PASS.
