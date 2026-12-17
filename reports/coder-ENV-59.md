# ENV-59 — отчёт кодера: перевыпуск экспорта, сайт из репозитория читки, страница «Практики»

Задача: `IMPROVEMENT-BACKLOG.md` → ENV-59 (открытый вопрос 5 `specs/ENV-56.md`, ADR 0046 «Что не трогаем»).
Ветка `autonomous-merged`, источник на момент публикации — HEAD `0e8e971587b3068cf05183570305e3ee367f47f4`
(«ENV-01: белый список — тест и отчёт ENV-57a»). Все числа ниже — из вывода команд (логи в `reports-local/_env59/`,
каталог игнорируется).

## 1. Публикация в AITH-2027 (`Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027`, main)

| Шаг | Как | Результат |
|---|---|---|
| Экспорт | неглубокий клон HEAD (`git clone --depth 1 file://…`) → Docker `course-tests:latest` (Python 3.12.16), `python -m practice_kit export --out /env59/reader` | `OK — предметов 33, файлов 1646, практик 7, коммит 0e8e971587b3` |
| Verify экспорта | там же, `python -m practice_kit verify /env59/reader` | `OK — предметов 33, файлов 1646 (лекций 17, практик 7, разминок 9)` |
| Размер | `site/publish_reader.py` | `137.8 МБ (1646 файлов)`, самый большой `practices/21. Последовательное тестирование/data/sessions.csv` — 9.9 МБ; порог 100 МБ не превышен |
| Публикация | `python site/publish_reader.py --export reports-local/_env59/reader --remote https://github.com/Alberelloo/Design_and_Analysis_of_Experiments-AITH-2027.git` (хост, Python 3.13.3) | `push: OK … → main (--force: снимок заменён целиком)`; `клон: verify OK — предметов 33, файлов 1646` |

- **Publish-коммит:** `68ddf0607e8a06c7f9792d20bb032d7975d565a0b5d6b32709c97e5bf495af07`
  `Publish 0e8e971587b3068cf05183570305e3ee367f47f4`; объектный формат sha256; история — 1 коммит.
  Предыдущий main был `ea407876f85bd042d9a36c55736c5ac8404269007c70b0f1f09c535d759c5907` (снимок заменён, как разрешено).
- **Клон публикации** (`git -c core.autocrlf=false clone --branch main`): Docker verify —
  `OK /env59/clone — предметов 33, файлов 1646 (лекций 17, практик 7, разминок 9), коммит Publish совпал`.
- **Сайт из клона** (код рабочего дерева с ENV-59): `python site/build_site.py --source repo --reader reports-local/_env59/clone` → rc 0:
  `practices page: course-1/practices.md, nav lines added: 1` · `lessons: 24` · `playbook pages: 5` · `bank pages: 9` ·
  `env: lessons 24, slides 492` (492 против 494 в source — известное отличие ENV-56c, фигуры практик не экспортируются, ENV-55).
- **Линкчек** (`python tests/linkcheck.py …`): сайт из клона — `files 1181, links 341, broken 0`;
  экспорт — `files 41, links 161, broken 0`; экспорт с ноутбуками (`--notebooks`) — `files 1115, links 177, broken 0`.

## 2. Страница «Практики» (`site/build_site.py`, только режим `--source repo`)

Что сделано (границы ENV-01: `build_pages`/`build_config`/`collect` не тронуты, как в ENV-56c — методы `ReaderSource` + вызовы из `main`):

- `ReaderSource.build_practices_page(docs_dir, modules)` — `practices/README.md` читки → `docs/course-1/practices.md`
  (`make_link_rewriter` с `from_page='course-1/practices.md'`, затем R3 `repo_file_links`); файла в читке нет — `None`, страница не строится.
  Вызов в `main` до `rewrite_docs` (абсолютные ссылки на источник переписываются и на этой странице).
- `make_link_rewriter.to_site`: `lectures/README.md` (с `../` или без) → страница курса — на странице «Практики»
  ссылка «[карте курса](../lectures/README.md)» экспорта стала `[карте курса](index.md)`.
- `ReaderSource.add_practices_nav(config_path, page)` — в готовый `mkdocs.yml` строка `    - Практики: course-1/practices.md`
  сразу после `    - Обзор курса: course-1/index.md` (конфиг пишет замороженный `build_config`); вызов в `main` после `build_config`.
- Найдено по ходу и исправлено (1 строка в `ReaderSource.modules()`): заголовок nav в repo-режиме был
  `«Курс 1. # Дизайн и анализ экспериментов»` — H1 README читки без номера (ENV-56a) не снимался регуляркой `^#\s*\d+\.\s*`;
  теперь `«Курс 1. Дизайн и анализ экспериментов»`, как в source-режиме. Закреплено в `test_ENV59`.

Результат на странице: H1 «Практики», 7 разделов `## <NN. имя папки>` в порядке `export.json`, 27 ссылок — все на страницы
стенда: `[карте курса](index.md)`, `[Открыть практику](p1.ipynb)…(p7.ipynb)`, опоры `l01.ipynb…l13.ipynb`/`p1.ipynb`/`p2.ipynb`
(в снимке: `(<NN. …/>)`, `(<../lectures/NN. …/>)`). Угловых ссылок, путей читки, репозитория источника — нет.
Часы `**Время:** X ч` в строках опор = `items[].hours` export.json (П1 1.5, П2 1.5, П3 3, П4 3, П5 1.5, П6 1.5, П7 3) — тест сверяет.
`mkdocs.yml` из клона разобран PyYAML (Docker, тег `python/object/apply:pymdownx.slugs.slugify` заменён заглушкой):
nav → «Курс 1. Дизайн и анализ экспериментов» (40 пунктов) → «Обзор курса», «Практики», «Разминки · …», занятия.

Режим `--source source` не изменился: страницы нет, nav без «Практик», сборка rc 0 (`tests/test_ENV59.py::test_env59_source_mode_has_no_practices_page`).

## 3. CI (`.github/workflows/pages.yml`, ENV-53)

Workflow уже собирает сайт из репозитория читки: `git -c core.autocrlf=false clone --depth 1 --branch main …AITH-2027.git reader`
→ `python site/build_site.py --source repo --reader reader` → `mkdocs build` → deploy-pages. Правок не потребовалось.
**Вручную после публикации:** GitHub → `Alberelloo/Hypothesis-Testing-Course` → Actions → «Сайт курса» → *Run workflow* →
ветка `autonomous-merged`. В логе шага «Клон репозитория читки» должно быть `читка: 68ddf06 Publish 0e8e971587b…`.
Если коммит ENV-59 пушится в `origin/autonomous-merged`, push-триггер (`site/**`) запустит workflow сам — Run workflow тогда не нужен.
Автоматической связки «публикация → запуск» нет (publication не создаёт push в источнике).

## 4. Прогоны

| Что | Результат |
|---|---|
| `python site/build_site.py` (source, хост) | rc 0: `lessons: 24`, `playbook pages: 5`, `bank pages: 9`, `env: lessons 24, slides 494`; `docs/course-1/practices.md` отсутствует, nav без «Практик» |
| Линкчек source-сайта | `files 1223, links 302, broken 29` — **до ENV-59**: те же 29 на чистом клоне HEAD `0e8e971` (упоминания репозитория источника в source-режиме — их убирает `rewrite_docs` только в repo-режиме; `index.md: PLAN.md`; «нет ссылки на банк со страницы»). Не входит в задачу, не менялось |
| Стенд `powershell -ExecutionPolicy Bypass -File reports-local/stand.ps1` | rc 0: `env: lessons 24, slides 494`; `kernel ok: {"connections": 0, "kernels": 0, …}`; статика `127.0.0.1:8000`: HTTP 200 **1738/1738** файлов бандла `site_build/env` (manifest: lessons 24, slides 494) |
| Docker `pytest tests/test_ENV59.py` | 5 passed (136.83 s) |
| Docker `pytest tests/test_ENV59.py tests/test_ENV56b.py tests/test_ENV56c.py tests/test_ENV34e_b.py tests/test_ENV01.py -q -m "not slow" -p no:cacheprovider` | **71 passed, 2 failed** (671.16 s). Оба падения — от параллельных правок ENV-60 в рабочем дереве (§7, п. 1), не от ENV-59: `test_ENV56b::test_env171_no_passport_in_reader_readmes` (снимок экспорта из клона HEAD против `README.md` рабочего дерева, где паспорт уже удалён) и `test_ENV34e_b::test_env163_bundle_matches_source_for_same_materials` (`env/build.py` в source-режиме берёт часы из паспорта README — в рабочем дереве его нет, `data/lNN.json` расходятся с repo-режимом). `test_ENV01.py` — все зелёные, включая `test_ENV01E_build_site_functions_unchanged` |
| Изолированная проверка тех двух тестов | чистый клон HEAD `0e8e971` + только три файла ENV-59 (`site/build_site.py`, `tests/test_ENV59.py`, `tests/test_ENV56c.py`), Docker: `test_env171_no_passport_in_reader_readmes` и `test_env163_bundle_matches_source_for_same_materials` — **зелёные** (25 passed; два `ENV01E` в неглубоком клоне падают только из-за `0e8e971^` — нет родителя, в полном прогоне на репозитории зелёные) |

Не запускались: slow-тесты (`-m "not slow"`), полный набор `tests/`; `mkdocs build` локально невозможен (нет mkdocs ни в хостовом Python 3.13,
ни в `.venv-tests`, ни в образе `course-tests`) — его делает workflow Pages.

## 5. Тесты

- `tests/test_ENV59.py` (новый, fixtures `exported`/`built` из `test_ENV56b`): страница построена и 27 ссылок = страницы стенда
  (сверка с `practices/README.md` экспорта); часы = `items[].hours`; линкчек сайта 0 проблем и страница проверена
  (детектор: дописанная `[битая](nope.md)` — ровно она в отчёте); nav «Практики» сразу после «Обзор курса», банк следом, заголовок без «# »
  (детектор: без строки nav / без «Обзор курса» / с другой целью — `None`, страница недостижима); source-режим — страницы нет, rc 0.
- `tests/test_ENV56c.py::test_env171_no_passport_on_site_pages`: `**Время:**` допускается дополнительно только на
  `course-1/practices.md` и только в строке `**Основывается на:** … · **Время:** X ч` (часы канона); `**Курс:**`/`**Статус:**`/`**Мини-блок:**`
  по-прежнему запрещены везде. Инвариант не ослаблен: форма строки сужена, числа сверяются с export.json.
- `tests/test_ENV56b.py` — правок не потребовалось.

## 6. Белый список ENV-01 (`tests/test_ENV01.py` не трогал — строки для формана)

`test_ENV01E_diff_within_whitelist` будет красным по двум новым путям, пока не добавлены строки `ALLOWED_RX`:

```python
    # ENV-59: страница «Практики» из репозитория читки; перевыпуск экспорта и сайта.
    r"^tests/test_ENV59\.py$",
    r"^reports/coder-ENV-59\.md$",
```

`site/build_site.py`, `tests/test_ENV56c.py` — уже в белом списке (ENV-56c). `test_ENV01E_build_site_functions_unchanged` зелёный:
из top-level функций менялась только разрешённая `make_link_rewriter` (остальное — методы `ReaderSource` и `main`).

## 7. Что осталось / на что обратить внимание

1. **Параллельные правки в дереве:** во время работы в рабочем дереве менялись 24 `README.md` занятий исходника и
   `tests/hours_canon.py` (ENV-60, паспорт `> **Курс:**` убран из README) — не мои, в коммит ENV-59 не включены.
   Экспорт для публикации делался из чистого клона HEAD `0e8e971`, поэтому публикация — снимок коммита, а не рабочего дерева.
   Из-за них же два теста красные в полном прогоне на рабочем дереве (§4) — на чистом клоне с файлами ENV-59 зелёные.
   Если ENV-60 меняет содержимое экспорта — после его коммита нужен перевыпуск (`practice_kit export` → `publish_reader.py`), тот же порядок.
2. Source-режим линкчек: 29 известных проблем (см. §4) — вне задачи.
3. Run workflow после публикации — вручную (§3), либо push ENV-59 в `autonomous-merged`.
