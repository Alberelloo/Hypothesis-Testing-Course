# ENV-01 (M1a) — отчёт тестера: независимая проверка инвариантов

**Роль:** TESTER · **Задача:** ENV-01 · **Спека:** `specs/ENV-01.md` · **Ветка:** `autonomous-merged` · **HEAD:** `bd314b6`
**Дата:** 2026-12-09 · **Окружение:** Windows, системный Python 3.13 (`python site/build_site.py`), Docker `course-tests:latest`.
**Границы:** код курса не правил; изменён только этот отчёт. Полный набор `tests/` не запускался (по заданию).

## Сводка

| Показатель | Значение |
|---|---|
| Инвариантов в спеке | 9: ENV-1, ENV-2, ENV-3, ENV-4, ENV-01-A…E |
| Покрыто проверками | 9 из 9 |
| PASS | 9 (ENV-01-A — с оговоркой, см. «Расхождения») |
| FAIL | 0 |
| Тестов `tests/test_ENV01.py` (Docker, `-m "not slow"`) | **20 passed**, 26.80 s |
| Сборка | rc 0; `lessons: 24`; `env: lessons 24, slides 493` (4.2 s) |
| Бандл `<OUT>/env/` | 114 файлов, 61.46 МБ; `vendor/` 5.00 МБ / 24 файла |

**Вердикт: ALL_PASS** (с одним расхождением «буква спеки vs трактовка» в ENV-01-A, не влияющим на офлайн-поведение;
решение — за ревьюером/архитектором).

## 1. Сборка и контракт (критерий 1)

```
$ $env:SITE_BUILD_DIR="...\Temp\env01_a"; python site/build_site.py
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 493
rc=0
```

- Дерево `<OUT>` = `docs/`, `hooks/`, `mkdocs.yml`, `env/` — прежний контракт + `env/`.
- `SITE_BUILD_DIR` изолирован: сборка в `...\env01_c` не тронула репозиторный `site_build/`
  (mtime до = после = `09.12.2026 21:33:20`), `git status` после сборок чист (кроме посторонних untracked
  `docs/design/one-pager-course-1.*`, не относящихся к ENV-01).
- Строка `env:` печатается после блока прежних строк (в спеке §A сказано «после `lessons:`» — фактически последняя
  строка `main()`; критерий 1 «прежние строки + env» выполнен, порядок на смысл не влияет).

## 2. Тесты (критерий 7)

```
$ docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" course-tests:latest \
    python -m pytest tests/test_ENV01.py -q -m "not slow"
....................                                                     [100%]
20 passed in 26.80s
```

`tests/test_ENV01.py` не менялся этим отчётом (файл из `bd314b6`); 20 тестов покрывают все 9 инвариантов,
включая ENV-01-B, которого не было в перечне ручных проверок задания.

## 3. Инварианты — независимые проверки

Все скрипты — вне репозитория (временный каталог), опираются только на `json`/`hashlib`/`ast`/`HTMLParser`.
Сборка для проверок — `...\Temp\env01_a\env`.

### ENV-1 — ноутбуки байт-в-байт

```
MANIFEST lessons 24 kinds 17 7 schema 1 product Лекторий
ENV-1 notebooks checked 24 mismatches 0 []
```

Для всех 24 занятий `sha256(env/notebooks/<slug>/<name>) == sha256(источник) == lesson.notebook.sha256`;
множество путей = множеству `lecture.ipynb`/`practice.ipynb` дерева; 17 theory + 7 practice.
**Статус: PASS.**

### ENV-2 — манифест, слайды, покрытие ячеек

```
ENV-2 total slides 493 issues 0 []
cells 1707  sum slides 493
slides по занятиям:
l01:29 l02:29 l03:25 l04:28 l05:26 l06:30 l07:20 l08:44 l09:15 l10:24 l11:7 l12:11
l13:21 l14:14 l15:10 l16:18 l17:22 p1:13 p2:13 p3:29 p4:16 p5:14 p6:20 p7:15
```

Проверено по каждому занятию: `slides ≥ 1`; в `data/<slug>.json` индексы `0..cells-1` подряд; каждая ячейка
либо ровно в одном слайде (`cells` или `notes`), либо `skip`; `cells[i].slide` = номер слайда; у каждого слайда
≥ 1 ячейка `content`/`fragment` (пустых нет); `len(slides) == lesson.slides`; `split ∈ {auto, marked}`;
sha256 `data` и `notes` совпадают с манифестом; `cell_ids` = id ноутбука. Сумма слайдов = **493**.
**Статус: PASS.**

### ENV-3 — авто-разбивка и `split_slides`

```
ENV-3 corpus marked/auto mismatches 0 []
ENV-3 synth auto   auto   [[0, 1], [2]]
ENV-3 synth marked marked [[0], [1, 2]]          # немаркированный пролог — в первый слайд, заголовок в marked не режет
ENV-3 setext/indent auto  [[0, 1], [2]]          # "===" и "    # t" слайда не начинают
ENV-3 subslide [('slide', None), ('subslide', 0)]
ENV-3 BuildError cases, unexpected: []           # notes-on-code, notes-first, empty-slide, slide_type/code/run вне множеств
```

Корпус: `split == "marked"` ⇔ есть ячейка с `metadata.slideshow.slide_type == "slide"` — расхождений 0
(в корпусе меток `slide` 0, все 24 занятия — `auto`). `split_slides` загружен `importlib` из `env/build.py`,
синтетика — отдельным скриптом, не тестом кодера.
**Статус: PASS.**

### ENV-4 — заметки/`skip` и граф импортов

```
ENV-4 notes/skip with source/outputs: 0 []
ENV-4 js modules reading notes/: ['notes.js']
ENV-4 graph read->notes False audience->notes False index->notes False presenter->notes True
```

Во всех `data/*.json` у ролей `notes`/`skip` ключей `source`/`outputs` нет; текст заметок — только в `notes/<slug>.json`
(пустые файлы `notes: {}` для занятий без заметок, в корпусе заметок нет: сумма `notes.cells` = 0);
единственный модуль, читающий `notes/`, — `js/notes.js`; статический граф импортов `read.js`/`audience.js`/`index.js`
до него не доходит, `presenter.js` — доходит.
**Статус: PASS.**

### ENV-01-A — офлайн-статика и vendor

```
ENV-01-A html external refs 0 []
ENV-01-A css/js external []
ENV-01-A vendor.json records 24 bad [] extra set() missing set()
ENV-01-A vendor licenses ['MIT', 'SIL OFL 1.1'] versions ['0.16.11', '14.1.0', '2.35.2']
URL в бандле (текстовые файлы без vendor.json/notebooks): только data/*.json
outside allowed keys (source/outputs/passport/title): 0
outside allowed keys без title (буква спеки): 9 — все slides[].title в data/l05.json
```

4 HTML: у значений `src/href/poster/srcset/action` нет `http(s)://` и `//`; в `css/` и `js/` нет `http(s)://`, `@import`,
внешних `url(...)`; `vendor.json` — 24 записи, каждая с `file/version/license/url/sha256`, sha256 всех файлов
`vendor/` совпадают, посторонних/недостающих файлов нет (markdown-it 14.1.0 MIT, KaTeX 0.16.11 MIT + шрифты
SIL OFL 1.1, plotly.js 2.35.2 MIT — зафиксировано и в ADR 0034 D7).
**Статус: PASS с оговоркой** — 9 внешних URL сидят в `slides[].title` (l05), а §ENV-01-A перечисляет только
`source`/`outputs`/`passport`. `title` — дословная подстрока `source` (§C.5), ресурсы не грузятся (CSP), но буква
инварианта не выполнена; в тесте кодера ключ `title` добавлен в исключения. См. «Расхождения».

### ENV-01-B — дословность данных

```
ENV-01-B issues 0 []
corpus output totals: text/plain 323, text/html 119, image/png 196,
  plotly 11, widget-view 3, stream 279, error 0
```

Для всех занятий: `cells[i].source == ''.join(nb.cells[i].source)`, `outputs` JSON-равны, `cell_ids` = id ноутбука,
`slide_type`/`code`/`run` — только из закрытых множеств. Счётчики выводов по корпусу совпадают с фактами спеки.
**Статус: PASS.**

### ENV-01-C — каркас и CSP

```
ENV-01-C problems []
```

В `index.html`, `read.html`, `audience.html`, `presenter.html` — CSP-meta из §D дословно; нет `<script>` без `src`,
нет атрибутов `on*`, нет `javascript:`, нет динамического `import(` в `env/js/*.js`; `env/` не пересекается с `docs/`;
`vendor/` содержит markdown-it, KaTeX (js+css+шрифты), plotly.
**Статус: PASS.**

### ENV-01-D — воспроизводимость

```
ENV-01-D files 114 114 differing 0 []
data/manifest equal True notebooks equal True
```

Сравнивал **полные деревья** `<OUT_A>/env` и `<OUT_B>/env` (две независимые сборки в разные временные каталоги):
состав относительных путей (114) и побайтное содержимое каждого файла — `manifest.json`, `data/*.json`,
`notes/*.json`, `notebooks/**`, 4 HTML, `css/app.css`, `js/*.js`, `vendor/**`; расхождений 0.
**Статус: PASS.**

### ENV-01-E — границы изменений

```
$ git show --name-only bd314b6        → 43 файла
outside whitelist []  ipynb []
$ git diff --name-only 3cb4ec4..HEAD  → env/**, site/build_site.py, tests/test_ENV01.py,
  specs/ENV-01.md, reports/coder-ENV-01.md, IMPROVEMENT-BACKLOG.md,
  docs/decisions/0034-*.md, docs/decisions/0035-*.md, docs/design/product-architecture.md
  (docs/PROGRESS.md в диапазоне не менялся)
build_site.py: diff только в main() (один хунк: importlib + build_bundle + строка env:)
build_site top-level funcs 23 23 identical True
main changed: True
```

BASE = `3cb4ec4` (родитель первого коммита с темой `ENV-01:`); все пути ⊆ «Можно менять» спеки, `.ipynb` нет;
AST всех функций верхнего уровня `site/build_site.py`, кроме `main`, идентичен BASE (23 функции).
**Статус: PASS.**

## 4. Чек-лист M1a по артефактам (без браузера)

| Пункт | Факт |
|---|---|
| 4 HTML | `index.html` (555 Б), `read.html` (737 Б), `audience.html` (748 Б), `presenter.html` (1383 Б) — есть |
| CSS | `css/app.css` — есть |
| JS-модули | `index.js`, `read.js`, `audience.js`, `presenter.js`, `render.js`, `store.js`, `notes.js` — 7 |
| `vendor/` | markdown-it, KaTeX (js/css/20 шрифтов), plotly; `vendor.json` 24 записи |
| Данные | `data/` — 24 JSON, `notes/` — 24 JSON, `notebooks/` — 24 `.ipynb` + 4 ассета (все — l10) |
| Демо-06 | `l06`: 80 ячеек → **30 слайдов**, `auto`; формулы — 32 markdown-ячейки с `$` |
| Выводы 06 | `stream` 18, `text/plain` 14, `text/html` 7, `image/png` 7; `error` 0; plotly/widget нет |
| Выводы 10 | plotly 11, widget-view 3 — как в спеке |
| Заметки/фрагменты 06 | 0 заметок, 0 фрагментов (в корпусе меток слайдов нет) |
| Паспорта | `readme.passport` заполнен из README занятий (строка `> **Курс:**`) |

**Итог чек-листа по артефактам: артефакты полные.** Из пяти типов выводов в `data/l06.json` присутствуют 4
(`stream`, `text/plain`, `text/html`, `image/png`); `error` в корпусе 0, plotly/widget-view — только лекция 10.
Визуально в браузере не проверялось (см. ниже).

## 5. Что проверить глазами в браузере (форман/заказчик)

Браузер и Node в тестах не запускаются — критерии 3–5 остаются процедурой. Протокол:

1. `python -m http.server 8000 --bind 127.0.0.1 --directory <OUT>/env` → `http://127.0.0.1:8000/`
   (не `file://`). Сеть отключить: DevTools → Network → Offline после загрузки страницы; перезагрузка не должна
   давать внешних запросов (кроме own origin).
2. `index.html`: оглавление из манифеста, 24 занятия, переход в `read.html#l06`.
3. `read.html#l06`: паспорт; формулы KaTeX; таблицы (`text/html` в `<iframe sandbox>` — проверить, что скрипты не
   исполняются и высота подогнана); `image/png`; решения в `<details>`; заметок и `skip` нет; код по правилу
   `show`/`collapse`/`hide`.
4. `presenter.html#l06`: текущий слайд, следующий слайд, панель заметок (для 06 пустая), таймер 90:00, N/M = 1/30,
   оглавление, кнопка «Аудитория»; клавиши `→ Space PageDown ← PageUp Home End F O Esc T Shift+T N`.
5. Второе окно `audience.html#l06`: `F` из ведущего открывает аудиторию; `→` двигает оба окна (BroadcastChannel),
   резерв `storage` — проверить после перезагрузки аудитории (`hello` → текущее состояние).
6. `audience.html#l10`: plotly — статичный график (`staticPlot`), widget-view — заглушка «Виджет доступен при
   исполнении»; ленивая загрузка `vendor/plotly/plotly.min.js` не должна падать (CSP `script-src 'self'`).
7. Тест безопасности: ноутбук с `<script>`/`on…=` в `text/html` и `javascript:`-ссылкой в markdown — скрипт не
   исполняется, ссылка не срабатывает; консоль без ошибок CSP (кроме ожидаемых блокировок).
8. Внешние ссылки в `slides[].title` l05 (`habr.com`, X5) ведут наружу при клике — решить, допустимо ли это
   для «офлайна» (ресурс не грузится, но навигация возможна).
9. Ссылки между занятиями (`../l04/`) не переписаны — известное ограничение M1a, не дефект.

## 6. Расхождения и наблюдения

1. **ENV-01-A, буква vs трактовка (не блокирует).** §ENV-01-A: «в `manifest.json` и `data/*.json` нет `http(s)://`
   вне `source`, `outputs`, `passport`». Фактически 9 URL есть в `data/l05.json` → `slides[].title` (заголовки
   слайдов с markdown-ссылками). Кодер расширил исключение ключом `title` и зафиксировал это в отчёте; `title` —
   дословная подстрока `source` (§C.5), внешне ничего не загружается (CSP). Рекомендация: либо поправить
   формулировку спеки (добавить `title`), либо снять URL из заголовка — решение архитектора/ревьюера.
2. **Лицензии `vendor/`:** гипотеза спеки «Всё — MIT» неверна: шрифты KaTeX — SIL OFL 1.1. Зафиксировано
   в `vendor.json` и ADR 0034 D7 — расхождение спеки с фактом, не дефект реализации.
3. **Порог `slow`:** тест ENV-01-D (вторая сборка) выполняется ~27 с в Docker — близко к порогу 30 с из спеки;
   при медленной машине стоит пометить `slow` (сейчас не помечен, набор `-m "not slow"` включает его).

## 7. Дефекты окружения (не задачи)

1. В рабочем дереве висят untracked `docs/design/one-pager-course-1.{md,docx,pdf}` — не относятся к ENV-01,
   в коммит не включать (проверено: `git status` чист по файлам задачи).
2. `env/__pycache__/` и `tests/__pycache__/` появляются после прогонов локальным Python; не отслеживаются git
   (в индексе нет) — гигиена, не дефект.
3. Репозиторный `site_build/` содержит устаревший бандл (сборка кодера), т.к. сборка шла без `SITE_BUILD_DIR`;
   на воспроизводимость не влияет, но при ручной проверке браузера брать свежий `<OUT>/env` (или пересобрать).
4. Docker-образ `course-tests:latest` доступен, тесты идут 26.8 с; сеть внутри не требуется.

## 8. Ограничения проверки

- Браузерные критерии 3–5 (синхронизация окон, рендер, клавиши, plotly/widget) не проверялись — только
  артефакты и статические проверки; PASS по ним требует процедуры из §5.
- Полный набор `tests/` не запускался (граница задания); проверялся только `tests/test_ENV01.py`.
