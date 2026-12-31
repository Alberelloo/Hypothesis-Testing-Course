# P1-07-4a — отчёт кодера B1 (DeepSeek Flash): относительные ссылки на ноутбук лекции + опечатка

Роль: кодер B1. Задача `P1-07-4a` (волна 4, пересмотр В-1: сайт отключён; `specs/P1-07.md` §4, I2, I7;
`reports-local/p1-07-briefs.md` «Волна 4 — B1»). База — `7c5daf15` (решения lead: В-1 пересмотрен); по ходу
работы coder C закоммитил `4eaf811d` (P1-07-4b, docs-only) — мой коммит `P1-07-4a` лежит поверх него, его
файлы не тронуты. Не push. Скиллы: `lecture-authoring`, `stats-review`.

## Что сделано

1. **`practice-kit/kit/refs.py` — относительный href вместо сайта.**
   - Удалены `SITE`, `COURSE`, `candidate_urls()` и https-маскировка.
   - `TEACHER_NB_DEPTH = "../../../"` — из `teacher/practices/p1/teacher/practice.ipynb` экспорта
     Teacher-репозитория (`site/build_versions.py:206`) три уровня вверх до `teacher/`;
     `LECTURES_DIR = "lectures"`, `LECTURE_FILE = "lecture.ipynb"`; `lecture_dirname()` — имя папки лекции
     из каталога курса (`1. Дизайн и анализ экспериментов/02. …`); `lecture_folder_href()` — пробелы → `%20`
     (кириллица как есть); `heading_fragment()` — пробелы → `-`, пунктуация без изменений.
   - `url(lecture, heading)` → `../../../lectures/<папка NN>/lecture.ipynb#<фрагмент>`.
   - `check_heading()` — заголовок есть **и единствен** среди ATX-заголовков `lecture.ipynb`
     (`_headings()` теперь кортеж с дублями; `count > 1` → `BuildError` «якорь неоднозначен»).
   - `slug()` оставлен (эквивалент `pymdownx.slugs.slugify(case="lower")`) — только для сайта/теста
     `test_site_slugify_unicode_true`; в ссылках не участвует.
   - `resolve(ref_id)` — как раньше, но возвращает относительный href.
2. **`practice-kit/kit/refs.toml`** — шапка-комментарий под новый механизм (поля не менялись:
   `[refs.<id>] {lecture, heading}`, 7 id).
3. **`practice-kit/kit/build.py`** — `render`-комментарий без сайта; `check_markdown`: маскировка https
   удалена, `TABLE_LINK_RX` расширен на любую ссылку в строке таблицы (`[…](…)`), добавлен
   `LINK_TARGET_RX` — адрес ссылки (относительный путь с цифрами `02`, `%20`) не считается числом текста
   ENV-135 (https-URL раньше вырезал `_normalize`); сетевой детектор `enrich.check_text` на относительные
   пути не реагирует. `report.md`/docstring сайта не упоминают. **Опечатка «проверивали» → «проверяли»**
   (`<summary>Что проверяли</summary>`, docstring `_assemble_v4`).
4. **Тексты `text/A1.md, K1.md, K2.md, M-delta.md`** — по требованию I2 «текст ссылки = текст заголовка»
   (и §4.5: ссылка встроена в прозу, человеческое название раздела): 16 ссылок `{{ref.*}}` переписаны
   так, что текст ссылки — точный заголовок лекции 02 (напр. `[Где ошибаются]({{ref.delta-mistakes}})`,
   `[Таблица «Когда какой метод»]({{ref.delta-table}})`, `[Сквозной пример: отношение двух средних —
   шаги 1–4]({{ref.delta-example}})`), предложения перестроены под именительный падеж. Числа-плейсхолдеры
   не менялись; блоки `templates.toml`/`blocks.json` `{{ref.*}}` не содержат.
   **`practice-kit/kit/validate.py`**: для ENV-135 ссылка `[…]({{ref.<id>}})` вырезается целиком
   (`REF_LINK_RX`, `_mask_ref_links`) — цифры в тексте-заголовке («шаги 1–4»: «4» нет в
   `allowed_constants`) — название раздела, а не число-утверждение каркаса. Без этого валидатор падал на
   «число 4 вне allowed_constants» в A1.md/M-delta.md.
5. **Тесты.**
   - `tests/test_P1_07_teacher.py`: I2 переписан под относительные href; проверяет: заголовок есть и
     единствен (`headings.count(...) == 1`), href = `../../../lectures/<папка 02>/lecture.ipynb#<фрагмент>`
     (`%20` в пути, `-` во фрагменте), конкретные примеры; `resolve` → ожидаемый href; дубль заголовка →
     `BuildError` (monkeypatch `_headings`); `render` → относительный href; ссылка в строке таблицы →
     `BuildError` (и относительная, и https); относительный href не сетевое обращение, посторонний https —
     ошибка; в собранной teacher-тетради: `https?://` нет, все ссылки — 7 пар
     «заголовок = текст ссылки» → `R.resolve(id)`, текст = заголовок, ссылки не в таблице.
     Опечатка в docstring/проверках → «Что проверяли»; `SITE_PREFIX`/slug-тест I2 удалены.
   - `tests/test_ENV34c_p1.py`: новый `test_i2_teacher_links_resolve_in_teacher_export_layout` — href
     разворачивается от `practices/p1/teacher/` (`posixpath.normpath` + `unquote`) в
     `lectures/<папка 02>/lecture.ipynb`, файл существует (папка курса), фрагмент = заголовок с
     `-`, заголовок единствен в лекции 02; https-ссылок нет; множество ссылок = 7 `(heading, href)` из
     refs.toml.
   - `tests/test_P1_05_teacher.py`: `test_m_delta_is_prose_with_section_links` — относительные href
     (было https), 7 ссылок.
6. **Каноническая пересборка.** `python -m practice_kit build p1-clt-delta-ecom --out
   .course-tools/work/p107/w4-canonical --reviewer «<прежний reviewer>; P1-07-4a: ссылки на ноутбук,
   опечатка»` → `OK … ячеек 69, чисел 90, сид 5101`.
   - `practice-kit/reviews/p1-clt-delta-ecom@1.json`: `notebook_sha256` `031b42ef…b634b3` →
     **`45332f5aa1cbee9faff10a7d8af1f2a4204748888c740f13abff6c825cc6be11`**; `reviewer` +=
     `; P1-07-4a: ссылки на ноутбук, опечатка` (CRLF сохранён, формат round-trip проверен).
   - `tests/p1_02_baseline.py`: `CANONICAL_TEACHER_NB_SHA256` → `45332f5a…cc6be11`, docstring → P1-07-4a;
     `CANONICAL_STUDENT_NB_SHA256` (`a8a39744…f2c667c`) и `CANONICAL_NUMBERS_SHA256` (`5d4f4954…4d8c6`)
     **не изменились** (проверено по manifest и sha файлов сборки), `CANONICAL_SEED = 5101`.
7. `reports/coder-P1-07-4a.md` (этот отчёт).

## Примеры href (все 7 id; лекция 02 — папка «02. Введение в тестирование гипотез и дизайн AB»)

Префикс у всех: `../../../lectures/02.%20Введение%20в%20тестирование%20гипотез%20и%20дизайн%20AB/lecture.ipynb#`

| id | фрагмент (`#…`) |
|---|---|
| `delta-example` | `Сквозной-пример:-отношение-двух-средних-—-шаги-1–4` |
| `delta-between-groups` | `Эффект-между-группами` |
| `delta-table` | `Таблица-«Когда-какой-метод»` |
| `delta-conditions` | `Условия-применимости-и-проверка` |
| `delta-mistakes` | `Где-ошибаются` |
| `ni-test` | `Non-inferiority-Tests-(тест-не-меньшей-эффективности)` |
| `mde` | `MDE-&-sample-size-calculation` |

В teacher-сборке 16 ссылок (7 разных пар «текст = заголовок 02» → href), https-ссылок нет. Проверка
пути: `posixpath.normpath("practices/p1/teacher/" + "../../../lectures/…/lecture.ipynb")` =
`lectures/…/lecture.ipynb` → файл лекции 02 в каталоге курса существует.

## Результаты прогонов (`.venv-tests\Scripts\python.exe`, Python 3.13.3)

- `pytest tests\test_P1_07_teacher.py tests\test_P1_07_kit.py tests\test_P1_05_case.py
  tests\test_ENV34c_p1.py tests\test_P1_02_kit_seed.py -q` → **46 passed in 96.38s**.
- `pytest tests\test_P1_05_teacher.py tests\test_P1_07_case.py tests\test_P1_07_lecture.py
  tests\test_AI_core_untouched.py tests\test_P1_02_voice.py tests\test_ENV34a.py
  tests\test_P1_02_contracts.py -q` → **173 passed in 72.88s**.
- `python -m practice_kit validate --all --strict` → 7/7 OK, ошибок 0, предупреждений 0.
- Сборка: 69 ячеек, 90 чисел, сид 5101; teacher sha `45332f5a…`; student/numbers sha не изменились;
  `manifest.review.reviewer` = запись ревью. `report.md` и docstring `build.py` сайт не упоминают;
  `проверивали` в `kit/*.py`, P1-текстах, тестах P1-07/ENV34c/P1_05_teacher — 0.
- Прогон `tests\test_P1_05_kit.py` (П2–П7 sha) не входит в целевой набор волны 4; изменения
  `build.py` выводы П2–П7 не затрагивают (в таблицах ссылок нет — проверено по `text/*.md` и
  `blocks.json`; `check_markdown` только валидирует). Тестер проверит П2–П7 в общем прогоне.

## Файлы коммита

`practice-kit/kit/refs.py`, `practice-kit/kit/refs.toml`, `practice-kit/kit/build.py`,
`practice-kit/kit/validate.py`, `practice-kit/skeletons/p1-clt-delta/text/{A1,K1,K2,M-delta}.md`,
`practice-kit/reviews/p1-clt-delta-ecom@1.json`, `tests/p1_02_baseline.py`,
`tests/test_P1_07_teacher.py`, `tests/test_ENV34c_p1.py`, `tests/test_P1_05_teacher.py`,
`reports/coder-P1-07-4a.md`.

Не входят: docs-файлы `4eaf811d` (coder C), `site/` не менялся (`unicode_slugs.py`/`unicode: true`
остаются), `templates.toml`/`blocks.json` не менялись (refs в блоках нет).

## Оговорки

- Текст ссылки = заголовок (I2) потребовал правки 16 ссылок в 4 текстах (`A1, K1, K2, M-delta`): раньше
  текст был косвенным («в таблице «Когда какой метод»»), теперь — точный заголовок; фразы перестроены.
  `K2` — только регистр («Таблица…»).
- Валидатор теперь вырезает ссылку `[…]({{ref.*}})` из подсчёта чисел ENV-135: иначе «шаги 1–4» из
  заголовка `delta-example` давало «число 4 вне allowed_constants». Числа вне ссылок проверяются как
  раньше.
- `check_markdown` вырезает адрес markdown-ссылки перед ENV-135 (относительный путь содержит `02`, `%20`);
  раньше https-URL вырезал `_normalize`. Строка таблицы с любой ссылкой — по-прежнему `BuildError`.
- На GitHub-рендере фрагмент `#<заголовок>` игнорируется (якорей у заголовков `.ipynb` нет): открывается
  ноутбук, раздел ищется Ctrl+F по тексту ссылки (= заголовку). JupyterLab/VS Code — относительный путь
  открывает лекцию (прокрутку к заголовку тестер проверит руками, §4.4).
