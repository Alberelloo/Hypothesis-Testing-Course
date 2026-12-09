# ENV-07: главная страница, паспорт-плашка, пустые титулы и дубль заголовка

Роль: кодер. Ветка `autonomous-merged`, HEAD `160346a`. Задача — четыре пункта замечаний
заказчика по «Лекторию» (среда `env/`), без правки ноутбуков и `site/build_site.py`.

## Что сделано

### 1. Главная страница (`env/index.html`, `env/js/index.js`, `env/css/app.css`)
- Занятия сгруппированы по **модулям M1–M7** в **порядке прохождения** (не по номеру):
  источник — раздел «Порядок прохождения» `PLAN.md` (`M1: 01→02→П1`, `M2: 04→08→06→07→П2`,
  …, `M7: 16→17→П7`). Парсинг — в `env/build.py` (`_parse_blocks`), результат — поле `blocks`
  в `manifest.json`; правило вынесено в код с комментарием.
- У каждого занятия: **номер** (`01`…`17` / `П1`…`П7`), **название**, **тип**
  (`лекция`/`практика`), **часы** (`1.5 ч`/`3 ч`), короткая подпись **«о чём»** (первая
  содержательная строка README занятия, без заголовка и паспорта) и ссылки **«Читать»**
  (`read.html#<slug>`) и **«Вести»** (`presenter.html#<slug>`).
- Часы и «о чём» берутся из README занятия на этапе сборки (`env/build.py`), а не дублируются
  руками: `hours` — из строки `**Время:** X ч` паспорта, `about` — первая строка обзора.
  Инлайн-математика подписи (`$\alpha$` в л06) рендерится через `renderMarkdownInline`.

### 2. Паспорт-плашка убрана со страниц среды
- Источник плашки — `readme.passport` в манифесте + рендер `.passport` в `read.js`. Убрано и то,
  и другое: поле `readme` из записи занятия в манифесте удалено, блок рендера паспорта в
  `read.js` удалён, стиль `.read .passport` в `app.css` удалён.
- Строки `> **Курс:** … · **Мини-блок:** … · **Время:** … · **Статус:** …` больше не попадают ни
  в чтение, ни на главную (инвариант ENV-26 проверяется по страницам среды и их приводным
  данным; `source`-ячейки занятий и `notebooks/*.ipynb` остаются байт-в-байт — ENV-1/ENV-01-B).

### 3. Пустой слайд-титул (`env/build.py`, `env/js/render.js`, `env/css/app.css`)
- Слайд из одного заголовка после дедупликации был пустым (26 таких слайдов в корпусе: титулы
  занятий и секции-разделители). Теперь такому слайду на этапе сборки даётся **подзаголовок**
  «тип · часы» (`Лекция · 1.5 ч`, `Практика · 3 ч` …) — поле `subtitle` слайда; `render.js`
  показывает его блоком `.slide-subtitle`. Ни один слайд не пуст (ENV-41).
- Заявленный кейс: `l10`, слайд 0 — `subtitle = "Лекция · 1.5 ч"`.

### 4. Дубль заголовка в чтении (`env/js/render.js`, `env/js/read.js`)
- В чтении заголовок показывался дважды: h1 `1.01. …` и первая ячейка `# 01. …`. В `render.js`
  добавлена `normalizeTitle` (ведущий номер `1.01`/`01`/`1.П1`/`П1`, точки, пробелы, дефисы,
  скобки и регистр убираются); `read.js` находит титульную ячейку по нормализованному совпадению
  с h1 и срезает её заголовок (`titleCell`). Дубля нет ни в одном занятии (ENV-42).

## Инварианты (тесты `tests/test_ENV07.py`, 5 шт.)
- `ENV-25`: все 24 занятия в `blocks` (M1–M7) ровно по одному разу; `hours == hours_canon.HOURS`
  (импорт канона, числа не дублируются); тип `theory`/`practice`; `about` непустой; `index.js`
  рендерит `manifest.blocks`, ссылки «Читать»/«Вести».
- `ENV-26`: `Мини-блок`/`Время:`/`Статус:` отсутствуют в `index/read/audience/presenter.html`,
  `manifest.json`, `js/*.js`, `css/*.css`, `notes/*.json`; в манифесте нет ключа `readme`,
  в `read.js` нет `passport`.
- `ENV-41`: у каждого слайда ≥ 1 непустой блок после дедупликации, иначе есть `subtitle` вида
  `Лекция|Практика · X ч`; `l10` слайд 0 — `Лекция · 1.5 ч`; `render.js` рендерит
  `slide.subtitle`/`.slide-subtitle`. Плюс синтетика `env._add_subtitles`.
- `ENV-42`: нормализованный заголовок первой markdown-ячейки == нормализованному h1 для всех 24
  занятий; `render.js` содержит `normalizeTitle`, `read.js` — `normalizeTitle` и `titleCell`.

## Проверки
- Сборка: `python site/build_site.py` → rc 0, `lessons: 24`, `env: lessons 24, slides 493`.
- `pytest tests/test_ENV01.py tests/test_ENV06.py tests/test_ENV07.py -q -m "not slow"` →
  **42 passed** (локально `.venv-tests`, numpy 2.5.5 / pytest 8.4.2).
- `node --check` для `render.js`, `read.js`, `index.js` — без синтаксических ошибок.

## Скриншоты до/после (`reports-local/shots/`, gitignored)

| Страница | До | После |
|---|---|---|
| Главная | [before-index.png](../reports-local/shots/before-index.png) | [after-index.png](../reports-local/shots/after-index.png) |
| Чтение l01 (нет дубля, нет плашки) | [before-read-l01.png](../reports-local/shots/before-read-l01.png) | [after-read-l01.png](../reports-local/shots/after-read-l01.png) |
| Аудитория l10, слайд 0 (не пустой) | [before-audience-l10-slide0.png](../reports-local/shots/before-audience-l10-slide0.png) | [after-audience-l10-slide0.png](../reports-local/shots/after-audience-l10-slide0.png) |

## Файлы изменены
- `env/build.py` — `_parse_blocks`, `_lesson_hours`, `_lesson_about`, `_add_subtitles`,
  `_slide_has_content`, `_token_slug`; поля `hours`/`about`/`block` и `blocks` в манифест;
  удалён `readme.passport`.
- `env/js/render.js` — `normalizeTitle`, рендер `slide.subtitle`.
- `env/js/read.js` — удалён рендер паспорта, дедупликация заголовка (`titleCellIndex`).
- `env/js/index.js` — главная по блокам с типом/часами/подписью/ссылками.
- `env/index.html` — подключены markdown-it + KaTeX для подписи.
- `env/css/app.css` — стили карточек главной, `.slide-subtitle`; удалён `.read .passport`.
- `tests/test_ENV07.py` — новый (5 тестов).
- `tests/test_ENV01.py` — `ALLOWED_RX` дополнен `tests/test_ENV07.py` и `reports/.*ENV-07.*`
  (стандарт ENV-06, не ослабление).

## Что осталось
- ENV-06b (живые виджеты) — не входит в эту задачу (зависит от ENV-02/03).
- Форман/архитектор: `docs/PROGRESS.md`, статус ENV-07 в `IMPROVEMENT-BACKLOG.md`, ревизия
  ADR 0034 (если потребуется) — по Definition of Done это не кодер.
- Полный slow-набор тестов не гонялся (ENV-07 не меняет ноутбуки и исполнение; быстрый набор
  ENV-01/06/07 зелёный).
