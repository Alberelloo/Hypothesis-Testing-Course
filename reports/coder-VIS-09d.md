# VIS-09d — код: (а) автокегль при переполнении, (б) заголовки code-стартовых слайдов 02/16

Спека: `specs/VIS-09d.md`. База: `autonomous-merged`; START реализации — родитель первого коммита с
`tests/test_VIS09d.py` (на момент коммита — `10ed737`, после коммита спеки `68ed8f2` в ветку легла чужая
мета-правка VIS-14 только в бэклог/PROGRESS; VIS-104-дифф задачи = 9 файлов ниже). Ноутбуки, фигуры, токены,
ядро, `env/manifest.json`/`data/*.json` руками не трогались (пересобираются `site/build_site.py`).

## Файлы

| Файл | Что |
|---|---|
| `env/js/deck.js` | (а) `contentOverflow()`, `autoShrink()`, вызов в `renderSlide()` перед `.deck-overflow` |
| `env/build.py` | (б) `DECK_TITLE_WINDOW`, `_atx_heading`, `_bold_lead`, `_deck_slide_title`; `_deck_marked_slides` → `_deck_slide_title`; `_slide_title`/`_atx_title` (чтение) не тронуты |
| `env/README.md` | Т.6: автокегль + правило заголовков |
| `env/css/app.css` | не менялся (механизм (а) — чисто JS) |
| `tests/test_VIS09d.py` | новый: VIS-100…VIS-104 + детекторы, браузерные (headless Chrome, skip без браузера) |
| `tests/test_VIS09c.py` | Т.4: `_expected_title` (VIS-31) → `build._deck_slide_title` + `_title_in_sources`; VIS-78 → `_deck_slide_title` |
| `tests/test_VIS09b.py` | Т.4: title-цикл VIS-72 → `build._deck_slide_title` + подстрока source |
| `tests/test_ENV01.py` | +3 строки `ALLOWED_RX` (`^specs/VIS-09d\.md$` уже была; всего блок VIS-09d — 4 строки) |
| `tests/README.md` | строка про `test_VIS09d.py` + история правок VIS-09d |
| `reports/coder-VIS-09d.md` | этот отчёт |

## (а) Автокегль — `env/js/deck.js`

- `contentOverflow()` (`deck.js:173-182`) — ровно прежняя формула замера в координатах холста:
  `max(child.offsetTop + child.offsetHeight) > body.clientHeight + 1 || body.scrollHeight >
  body.clientHeight + 1 || canvas.scrollHeight > canvas.clientHeight + 1`; `offset*`/`scrollHeight`
  не зависят от `transform: scale(k)`, фигуры/`stage` не трогаются.
- `autoShrink()` (`deck.js:188-213`):
  1. сброс `canvas.style.removeProperty` для `--slide-font-title/lead/body` (canvas переиспользуется);
  2. если `!contentOverflow()` — выход (полный кегль);
  3. лестница `s = 1…` с шагом `SHRINK_STEP = 4` (`deck.js:185`): `value = Math.max(floor,
     defaults[name] - SHRINK_STEP * s)`; `SHRINK_VARS` (`deck.js:186`) — только
     `--slide-font-title`, `--slide-font-lead`, `--slide-font-body`; `--slide-font-caption` не трогается;
     уменьшение только через `canvas.style.setProperty(name, value + 'px')`; выход по
     `!contentOverflow()` или исчерпании лестницы (title 64→…→24, lead 44→…→24, body 36→32→28→24).
- `renderSlide()` (`deck.js:215-…`): после вставки `canvas` в `stage` — `autoShrink()` (`:267`), затем
  `contentOverflow()` → `.deck-overflow` (`:268-…`). `fit()`/переключение/тема не менялись; повторный
  рендер (тема/ресайз) сам делает сброс+пересчёт. `layout` читается как раньше, `overflow: hidden` нет.

**Отступление от Т.1 (см. «Расхождения»):** на слайдах с KaTeX пол кегля заголовка — `2N`, иначе
`N` (`deck.js:203-206`). Причина: KaTeX-скрипты (`.mtight`/`.sizing.size1`) — 0.5em от `.katex`; при
`--slide-font-title: 24px` их computed кегль 12 px < N, и существующий браузерный VIS-28
(`test_VIS09b.py::test_vis28_29_browser_font_scale_and_overflow_indicator`, не ослаблялся) краснеет:
`minSize 12 < 24 × k (= 16)`. С полом `2N` (48 px) `.katex` → 48, скрипты → 24 ≥ N.
Каждый шаг лестницы по-прежнему ≥ N; формула ступени та же, меняется только нижний пол заголовка на
слайдах с формулой. CSS не менялся (VIS-28 структурный парсит CSS и требует `var(--slide-*)`).

## (б) Заголовки — `env/build.py`

- `DECK_TITLE_WINDOW = 8` (`build.py:497`), `_atx_heading(source)` (`:500-509`) — уровень + текст ATX с
  первой **непустой** строки; `_bold_lead(source)` (`:512-522`) — текст `**…**`/`__…__` из начала
  (strip крайних пробелов и одного хвостового `.:;!?`); `_deck_slide_title(slide, nb_cells)`
  (`:525-548`): (1) ATX relaxed по любой markdown-ячейке слайда → (2) bold-лид первой markdown-ячейки →
  (3) ближайший предшествующий ATX H2–H4 в окне 8 ячеек назад от `slide.cells[0]` → (4) `«Слайд N+1»`.
- `_deck_marked_slides`: `slide['title'] = _deck_slide_title(...)` (`build.py:817`). `_slide_title`/
  `_atx_title` (чтение) не менялись; auto-колоды по-прежнему берут `s['title']` чтения.

| Слайд | Было | Стало | Источник (cell) | Правило |
|---|---|---|---|---|
| l02 n19 | «Слайд 20» | «Итоги» | `c110`, `\n### Итоги` (строка 2) | 1 (ATX relaxed) |
| l16 n11 | «Слайд 12» | «Визуализация и интерпретация графиков» | `CVSyTdhDEZDp` (i=52), `## …` | 3 (предш. ATX H2) |
| l16 n13 | «Слайд 14» | «Пример: корпус A/B-тестов компании» | `rZQRF3IdSodB` (i=58), `## …` | 3 (предш. ATX H2) |
| l16 n14 | «Слайд 15» | «Что получилось» | `b10d-estimate-res-md` (i=62), `**Что получилось.**` | 2 (bold-лид) |
| l16 n15 | «Слайд 16» | «Эффект малых исследований» | `NC2Gv9JnmvCn` (i=67), `### …` | 3 (предш. ATX H3) |

Проверено на собранном бандле (`site_build/env/data/l02.json`, `l16.json`): 5 заголовков совпадают,
`сумма слайдов чтения 513`, `сумма deck_slides 500`, 02 — 20, 16 — 16, `schema_version 2`. Дубли
n11=n10 и n13=n12 — осознанное следствие правила (Т.2), не дефект.

## Ре-бейзлайн title-стражей (не ослаблен)

- `tests/test_VIS09c.py`: `_expected_title(nb_cells, slide)` = `build._deck_slide_title(...)`; для не-«Слайд N»
  сверяет `title` с ожиданием и проверяет `title` как подстроку source какой-то markdown-ячейки ноутбука
  (иначе возвращает None → проблема VIS-31); `_vis31_problems` не менялся; VIS-78 (`:665`) —
  `build._deck_slide_title`. Проверки source/чисел/структуры не тронуты.
- `tests/test_VIS09b.py`: title-цикл VIS-72 — ожидание `build._deck_slide_title(...)` + проверка подстроки
  source; проверки cells/role/source не тронуты.
- `tests/test_ENV01.py`: `ALLOWED_RX` +3 строки (`tests/test_VIS09d.py`, отчёты, циклы); строка
  `specs/VIS-09d.md` была добавлена ещё в коммите спеки — блок VIS-09d = 4 строки.

## Прогоны

### Браузер (headless Chrome, нативно)

- `tests/test_VIS09d.py -k browser`: **2 passed**; факты в `site_out/vis09d/browser-overflow-facts.json`.
- `tests/test_VIS09b.py -k browser`: **6 passed** (включая `test_vis28_29_browser_font_scale_and_overflow_indicator`
  и мутанты VIS-28).

Факты переполнения 02/16 (браузерный замер, 1280×900, k = 0.666667):

- **02**: до — 10 слайдов `{1, 8, 9, 11, 12, 14, 15, 16, 18, 19}` (Ф.9); после — **9**:
  `{1, 8, 9, 11, 12, 14, 15, 16, 18}`. Ушёл n19 (body 28 px, title 56 px — влез без исчерпания до N).
  На всех оставшихся переполненных `--slide-font-body` = 24 px; на не-переполнявшихся слайдах (n0, n2 и др.)
  body = 36 px, title = 64 px (сброс переменных работает).
- **16**: до — 2 слайда `{13, 14}` (Ф.9); после — **1**: `{14}` (body 24 px, title 48 px — пол KaTeX).
  n13 (forest) влез после уменьшения заголовка (body 28, title 56) — ср. прогноз спеки «n13 остаётся»;
  это в пределах `PRE_OVERFLOW ⊆`, VIS-101 выполнен.
- l11 n5 (самый длинный текстовый слайд с формулой, выбор VIS-28) остаётся переполненным
  (`--slide-font-body` 24, title 48, `minSize` 24 ≥ N×k; индикатор `indicator == True`) — VIS-28-browser зелёный.

### Docker (fast-набор)

```
docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" -w /work course-tests:latest \
  python -m pytest tests/test_VIS09d.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_VIS09a.py \
  tests/test_ENV68.py tests/test_ENV01.py tests/test_AI_core_untouched.py tests/test_VIS08a.py \
  tests/test_VIS13.py -q -m "not slow" -p no:cacheprovider -rfEs
```

- Первый полный прогон (до исправлений двух дефектов собственного теста): `3 failed, 230 passed, 10 skipped
  in 1400.82s (0:23:20)`; падали: `test_VIS09d.py::test_inv_vis102_titles_from_existing_text` (ошибка
  проверки в самом тесте: `'_slide_title' not in marked` ловило `_deck_slide_title`), `test_VIS09b.py::
  test_vis72_deck_only_from_cells` (подстрочная проверка портила ссылки с `_` в URL при снятии `_` из
  source) и `test_VIS13.py::test_vis106_vis80_vis83_not_weakened` (см. «Расхождения» п. 5).
- После исправления двух ошибок тестов, Docker: `tests/test_VIS09d.py tests/test_VIS09b.py
  tests/test_VIS09c.py tests/test_VIS13.py` → `1 failed, 75 passed, 9 skipped in 130.76s (0:02:10)`;
  единственный красный — `test_VIS13.py::test_vis106_vis80_vis83_not_weakened` (конфликт границ, п. 5).
- После коммита, Docker: `tests/test_VIS09d.py tests/test_ENV01.py` → `35 passed, 2 skipped in 100.39s
  (0:01:40)` (VIS-104-границы и белый список ENV-01 на закоммиченном диффе зелёные; 2 skip — браузер без
  Chrome в контейнере). Логи: `%TEMP%\vis09d-docker.log`, `%TEMP%\vis09d-docker2.log`,
  `%TEMP%\vis09d-docker3.log`.

### Нативно

- `python site/build_site.py` → rc 0, `env: lessons 24, slides 513`.
- `python design/build_tokens.py --check` → rc 0 (`design/tokens.json: OK`).

## Расхождения со спекой

1. **Главное: T.1 «title/KaTeX уменьшаются до 24» конфликтует с браузерным VIS-28.** KaTeX-скрипты
   (`.mtight`/`.sizing.size1`) — 0.5em от `.katex`; при `--slide-font-title: 24px` их computed кегль 12 px,
   и `test_VIS09b.py::test_vis28_29_browser_font_scale_and_overflow_indicator` (не ослаблялся) падает:
   `minSize 12 < N × k`. Решение: на слайдах с KaTeX пол кегля заголовка — `2N` (48 px), иначе `N`
   (24 px); лестница и формула ступени сохранены, все значения ≥ N. Следствие: l16 n14 (формулы) остаётся
   переполненным (прогноз спеки — «ожидаемо влезает»); это ⊆ `PRE_OVERFLOW` и VIS-101 выполнен. Без пола
   VIS-28 красный, а ослаблять тест запрещено.
2. **Прогноз переполнения (Т.1/«Математическая корректность») не совпал с фактом по n13 l16:** forest-слайд
   влез (заголовок уменьшился → телу/фигуре стало больше места), хотя спека ожидала, что останется.
   Инвариант «множество переполненных после ⊆ прежнего» соблюдён; остаточные переполненные 02: 9, 16: 1.
3. **Число строк `ALLOWED_RX`:** в спеке/задаче «4 строки», из них `^specs/VIS-09d\.md$` уже была в
   `tests/test_ENV01.py` (добавлена коммитом спеки), поэтому кодер добавил 3 новые строки — блок VIS-09d
   в списке содержит ровно 4.
4. `env/css/app.css` не менялся (в спеке — «изменения НЕ ожидаются»); `env/README.md` дополнен оговоркой
   про пол 2N на слайдах с формулой (следствие п. 1).
5. **`tests/test_VIS13.py::test_vis106_vis80_vis83_not_weakened` (VIS-106) краснел — прямое противоречие
   спеки и границ (снято кругом 2, см. «Круг 2»).** Спека Т.4 требует ре-бейзлайна title-проверок
   `tests/test_VIS09c.py` (`_expected_title` и строка VIS-78 в `_vis78_problems`), а VIS-13-страж VIS-106
   (`tests/test_VIS13.py:349`) разрешал в `tests/test_VIS09c.py` менять только `VIS09C_REBASELINE_FNS`
   (4 функции VIS-79/82), иначе «функция изменена». В круге 1 `tests/test_VIS13.py` не правился (запрет),
   тесты-стражи не подгонялись; уточнением формана от 2026-12-20 (Т.7) разрешено ровно allowlist
   title-функций — круг 2 ниже.

## Круг 2: `tests/test_VIS13.py` (VIS-106) — разрешённые title-функции VIS-09c (Т.7)

Уточнение формана (2026-12-20) в `specs/VIS-09d.md` (раздел «Уточнение формана…», Т.7).

- **Что добавлено в allowlist** (`tests/test_VIS13.py`, отдельное множество с комментарием):
  ```python
  VIS09C_VIS09D_FNS = {
      '_expected_title',
      '_vis78_problems',
  }
  ```
  `vis106_unchanged_problems` пропускает функции из `VIS09C_VIS09D_FNS` наряду с `VIS09C_REBASELINE_FNS`
  (VIS-79/82); докстринг обновлён. **VIS-80/83 и прочие стражи — по-прежнему нельзя.**
- **Точный состав по диффу:** `git diff 68ed8f2..HEAD -- tests/test_VIS09c.py` (через
  `_function_sources` теста VIS-13) — изменены ровно две функции: `_expected_title` (VIS-31) и
  `_vis78_problems` (VIS-78); helper'ы не менялись, новых функций нет.
- **Новый тест** `test_vis106_vis09d_title_fns_allowed_but_vis80_vis83_guarded`:
  `VIS09C_VIS09D_FNS == {'_expected_title', '_vis78_problems'}`; изменённые функции `test_VIS09c.py`
  относительно коммита спеки VIS-13 = `VIS09C_REBASELINE_FNS | VIS09C_VIS09D_FNS`; `vis106_unchanged_problems`
  на текущем дереве == []; мутанты `_expected_title`, `_vis78_problems` (изменённое тело) — **зелёные**;
  мутанты `test_inv_vis80_ai_core_layer`, `_vis83_reading_problems`, `test_inv_vis83_reading_marked_equals_auto`
  — **красные** (сообщение называет функцию).
- `tests/test_ENV01.py` — без новых строк: `^tests/test_VIS13\.py$` уже в `ALLOWED_RX`.
- **Docker (5 файлов, до коммита):** `tests/test_VIS09d.py tests/test_VIS13.py tests/test_VIS09b.py tests/test_VIS09c.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider -rfEs` →
  `103 passed, 8 skipped in 201.73s (0:03:21)` (skip — headless Chrome в контейнере). Лог:
  `%TEMP%\vis09d-docker4.log`.
- **После коммита круга 2** Docker `tests/test_VIS13.py -q -m "not slow"` проявил вторую зависимость:
  `test_vis107_boundary_task_diff_within_allowed` — `_closing_commit` брал **последний** коммит, меняющий
  `tests/test_VIS13.py` (им стал коммит VIS-09d с темой `VIS-09d:`), и VIS-107 ждал тему `VIS-13:`.
  **Вынужденное дополнение в том же файле:** `_closing_commit` теперь берёт последний коммит с темой
  `VIS-13:` (коммиты других задач, меняющие тест, закрывающим не считаются); добавлен детектор
  `test_vis107_detector_foreign_commit_touching_test_not_closing` (синтетическая история: коммит `VIS-09d:`
  после закрывающего VIS-13 не меняет границы VIS-13). Остальные проверки VIS-107/108 не тронуты.
  Повторный прогон `tests/test_VIS13.py -q -m "not slow"` в Docker после коммита на чистом дереве:
  `15 passed in 14.47s` (лог `%TEMP%\vis09d-docker6.log`).

## Проверки на края

- Ноутбуки 02/16 не тронуты (sha256 = базе); `metadata.slideshow` не менялся; новые слои в
  `test_AI_core_untouched.py` не добавлялись.
- `tests/test_VIS09d.py`: VIS-100 (структура + лестница + детекторы + браузерный стенд), VIS-101 (формула
  замера + детекторы + браузерные 02/16), VIS-102 (таблица Т.2 + приоритет/окно/bold/ATX relaxed +
  `_slide_title` не менялся), VIS-103 (513/500, 20/16, schema 2, ноутбуки = базе), VIS-104 (границы
  START..<закрывающий>, списки, синтетическая история).

## Круг 3 (FIX ревьюера Б-1, `reports/reviewer-VIS-09d.md`): VIS-104 — круг 2 и учётные коммиты

Код/реализация не трогались; изменены только `tests/test_VIS09d.py` и этот отчёт. Уточнение формана
(2026-12-20, Т.1/VIS-104 — круг 2) в `specs/VIS-09d.md`.

- **Allowlist:** в `ALLOWED_RX` добавлена строка `r'^tests/test_VIS13\.py$'` (Т.7; круг 2 `5c905a8`); из
  `FORBIDDEN_RX` (`^tests/(?!…)`) `test_VIS13.py` исключён; в `test_inv_vis104_detector_lists`
  `tests/test_VIS13.py` перенесён из `banned` в `allowed`; в `banned` добавлены `specs/VIS-08b.md`,
  `specs/VIS-14.md`; проверено, что `env/css/app.css` — разрешённый путь (в `ALLOWED_RX`, не в `FORBIDDEN_RX`),
  а `figures/**`, `env/manifest.json`, ноутбуки — forbidden. Детектор «`tests/test_VIS13.py` вне разрешённых»:
  при удалении строки из `ALLOWED_RX` `outside_allowed(['tests/test_VIS13.py'])` непуст (проверка в try/finally
  с восстановлением списка).
- **Окно VIS-104 по коммитам задачи:** `TASK_TOPIC_RX = ^VIS-09d:`; `ACCOUNTING_PATHS` = учётные пути
  (`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`, `specs/VIS-08b.md`, `specs/VIS-14.md`, а также
  `specs/VIS-09d.md` и `tests/test_ENV01.py`, которые учётный `24470b6` тоже менял: уточнение Т.1/Т.7 и
  4 строки белого списка). `_commit_subject`/`_commit_paths` (diff-tree), `_task_commits` = коммиты темы
  `VIS-09d:` в `START..HEAD`, пути которых не ⊆ `ACCOUNTING_PATHS`; `_task_paths` — объединение путей
  коммитов задачи; `_closing_commit` = последний коммит темы `VIS-09d:`, меняющий `tests/test_VIS09d.py`
  (не голый HEAD). Учётный `24470b6` в выборку не входит; `5e71809` (отчёт ревьюера, тема `VIS-09d:`) —
  входит как коммит задачи (его путь разрешён), закрывающим не становится.
- **`test_inv_vis104_boundary_task_diff_within_allowed`** теперь проверяет каждый коммит задачи отдельно
  (`outside_allowed`/`in_forbidden` по путям коммита), закрывающий ∈ коммитов задачи, в диффе есть
  `tests/test_VIS13.py` (круг 2), а учётные пути (`IMPROVEMENT-BACKLOG.md`, `docs/PROGRESS.md`,
  `specs/VIS-08b.md`, `specs/VIS-14.md`) в дифф задачи не входят.
- **Синтетическая история:** кейс «реализация → круг 2 (`tests/test_VIS13.py`) → учётный коммит (6 учётных
  путей) → тестер (`tests/test_VIS09d.py`) → отчёт ревьюера → коммит после закрывающего с `figures/runner.py`»:
  `_closing_commit` = коммит тестера (не отчёт ревьюера и не учётный), пути задачи = объединение коммитов
  задачи (без учётных и без `figures/runner.py`), `outside_allowed`/`in_forbidden` пусты; мутант «коммит задачи
  с `figures/runner.py`» — красный; мутант «учётный коммит с `figures/runner.py`» (не только учётные файлы) —
  не игнорируется, красный.
- **Docker (3 файла, до коммита):** `tests/test_VIS09d.py tests/test_VIS13.py tests/test_ENV01.py -q -m "not slow"
  -p no:cacheprovider -rfEs` → `50 passed, 2 skipped in 121.40s (0:02:01)` (skip — headless Chrome в
  контейнере; лог `%TEMP%\vis09d-docker8.log`). После коммита — `tests/test_VIS09d.py` на чистом дереве
  (лог `%TEMP%\vis09d-docker9.log`), итог ниже.

### Круг 3 на чистом дереве после коммита

- Docker `tests/test_VIS09d.py -q -m "not slow"`: `10 passed, 2 skipped in 57.04s` (лог
  `%TEMP%\vis09d-docker9.log`); после коммита VIS-104 прошёл на закоммиченном окне (коммиты
  `b615f1d`, `5c905a8`, `6ec86c1`, `5e71809`; учётный `24470b6` не входит; `tests/test_VIS13.py` в диффе).
