# ENV-01 (M1a) — отчёт кодера: каркас «Лектория», модель слайдов, бандл, режимы чтения/аудитории

**Роль:** CODER · **Задача:** ENV-01 · **Спека:** specs/ENV-01.md · **Ветка:** autonomous-merged.

## Итог

Собран статический бандл «Лекторий» из 24 ноутбуков курса без правки занятий и без исполнения кода.
Сборка и тесты зелёные; границы спеки соблюдены (ноутбуки, README, bank/, playbook/, часы и паспорта не тронуты).

- Сборка: `lessons: 24`, `env: lessons 24, slides 493` (rc 0).
- Тесты `tests/test_ENV01.py`: **20 passed** (локально в venv 16.26 c; в Docker `course-tests:latest` 24.64 c).
- Размер бандла `site_build/env/`: **61.46 МБ** (114 файлов), из них `vendor/` — **5.00 МБ** (24 файла).

## Что сделано по файлам

### Новое — `env/` (исходники оболочки)

- `env/build.py` — stdlib-модуль сборки бандла: `BuildError`, `split_slides(nb)`, `build_lesson_data(nb, lesson)`,
  `build_bundle(modules, out)`. Реализует §C (модель слайдов), §B (манифест и данные), §A (раскладка бандла).
- `env/index.html`, `read.html`, `audience.html`, `presenter.html` — четыре окна; CSP-meta в `<head>` каждого
  (политика из §D дословно); без инлайн-скриптов и `on*`.
- `env/css/app.css` — крупная типографика, системные шрифты, светлая/тёмная тема по `prefers-color-scheme`,
  без меню и дерева файлов.
- `env/js/render.js` — рендер пяти типов выводов по §D (markdown-it + KaTeX для `$…$`/`$$…$$`, `text/html` только
  в `<iframe sandbox="allow-same-origin" srcdoc>`, `image/png` в `data:` URI, plotly статичный, widget — заглушка);
  правило показа кода C.7 и `<details>` «Решение».
- `env/js/store.js` — состояние `{lesson, slide, fragment}` и канал `BroadcastChannel('lectorium.v1')` с резервом
  `storage` (ключ `lectorium.state.v1`); ведущий — единственный, кто меняет состояние.
- `env/js/notes.js` — единственный модуль, читающий `notes/`; импортируется только `presenter.js`.
- `env/js/{index,read,audience,presenter}.js` — режимы: оглавление, чтение (паспорт, решения свёрнуты, без заметок),
  аудитория (полноэкранный слайд, fragment по шагу), ведущий (текущий/следующий слайд, заметки, таймер 90:00, N/M,
  оглавление, кнопка «Аудитория», клавиши §F).
- `env/vendor/` — браузерные UMD-сборки: markdown-it 14.1.0, KaTeX 0.16.11 (+ 20 шрифтов `.woff2`),
  plotly.js 2.35.2; `env/vendor/vendor.json` — 24 записи `{file, version, license, url, sha256}`.
- `env/README.md` — что такое «Лекторий», как открыть бандл (http-сервер, не `file://`), раскладка, клавиши,
  разметка слайдов, ограничения M1a.

### Изменено

- `site/build_site.py` — только `main()`: загрузка `env/build.py` через `importlib` и вызов `build_bundle(modules, OUT)`
  последним шагом; строка `env: lessons N, slides M`; ошибка `BuildError` → `sys.exit(1)` со stderr
  `env: <id>: ячейка <i>: <причина>`. Остальные функции верхнего уровня не тронуты (ENV-01-E).
- `docs/decisions/0034-lecture-environment.md` — D7: лицензии JS-ассетов записаны фактически (см. ниже).
- `tests/test_ENV01.py` — тест на каждый инвариант ENV-1…ENV-4 и ENV-01-A…E.

## Решения спеки, реализованные

- §A: бандл пишется в `<OUT>/env/` последним шагом; копируются только 4 группы (`*.html`, `css/`, `js/`, `vendor/`);
  ноутбук — `shutil.copyfile` байт-в-байт; локальные картинки markdown-ячеек — ассеты (фильтр как `copy_images`),
  отсутствующий ассет — `WARNING` в stderr; контракт сборки сохранён.
- §B: манифест и `data/<slug>.json` / `notes/<slug>.json` в точном порядке ключей, `ensure_ascii=False, indent=1`;
  счётчики `outputs` по корпусу совпали со спеки (§2): `text/plain` 323, `text/html` 119, `image/png` 196, plotly 11,
  widget-view 3, `stream` 279, `error` 0.
- §C: модель слайдов (`split_slides`) — валидация метаданных, авто-разбивка по ATX-заголовку `^ {0,3}#{1,6}\s+\S`,
  режимы `auto`/`marked`, `subslide`/`parent`, пустой слайд запрещён, правило C.7.
- §D/E: рендер без исполнения; демо-лекция 06 → 30 слайдов из 80 ячеек, все типы выводов кроме plotly/widget;
  plotly/widget — на лекции 10 (11 plotly + 3 widget-view, как в спеке).
- §F: два окна + синхронизация; клавиши ведущего.
- §G: только stdlib в сборке, Node/сборщика нет, внешних доменов/CDN/веб-шрифтов в бандле нет.

## Выводы прогонов

Сборка (системный Python 3.13, `python site/build_site.py`):

```
lessons: 24
playbook pages: 5
bank pages: 9
env: lessons 24, slides 493
rc=0
```

Тесты (Docker `course-tests:latest`):

```
$ docker run --rm -v "C:/Users/Ivano/Desktop/Hypothesis-Testing-Course:/work" course-tests:latest \
    python -m pytest tests/test_ENV01.py -q -m "not slow"
....................                                                     [100%]
20 passed in 24.64s
```

Локально (`.venv-tests`): `20 passed in 16.26s`. Полный набор тестов курса не запускался (граница задачи).

## Отклонения от гипотезы спеки (зафиксировано)

- **Шрифты KaTeX — не MIT, а SIL OFL 1.1.** Спека §G предполагала «Всё — MIT»; по факту дистрибутив KaTeX:
  JS/CSS — MIT, шрифты — SIL OFL 1.1. В `vendor.json` и ADR 0034 D7 записано фактически.
- **`application/vnd.plotly.v1+json` в ноутбуках — вложенный объект, а не JSON-строка** (проверено на лекции 10);
  рендер принимает оба варианта.
- **Заголовок слайда — дословная подстрока исходника** (§ «Математическая корректность»), поэтому в слайдах лекции 05
  заголовок содержит markdown-ссылку с URL. Инвариант ENV-01-A трактуется как «нет `http(s)://` вне
  `source`/`outputs`/`passport`/`title`»: `title` — подстрока `source`, это данные-текст, а не ресурс; внешние ресурсы
  при этом не загружаются (CSP + проверка html/css/js). Заголовок слайда рендерится markdown (KaTeX/ссылки).
- **Пустой слайд (C.6)** в RISE-семантике не возникает из markdown/code-ячеек: метка `slide`/`subslide` всегда даёт
  ячейку контента. `BuildError('пустой слайд')` покрыт синтетикой «метка `slide` на `raw`-ячейке» (`raw` → роль `skip`
  по C.4, открытый слайд остаётся пустым). Задокументировано в `env/README.md`.

## Что не покрыто (границы M1a)

- Исполнение кода, кнопка ▶, `run` как поведение (ENV-02); живые виджеты/интерактивный plotly (ENV-03);
  команда запуска одной строкой и офлайн-пакет окружения (ENV-04).
- Ручной чек-лист критериев 3–5 (два окна на одном ноутбуке, формулы/таблицы/PNG в 06, plotly/widget в 10) — это
  процедура тестера с логом действий (`reports/tester-ENV-01.md`), браузер в тестах не запускается.
- Переписывание ссылок R1–R3 (`../l04/`) — M3–M4; публикация бандла и вывод MkDocs — вне M1a.
